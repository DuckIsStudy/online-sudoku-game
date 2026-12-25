"""Quản lý kết nối TCP Client có timeout, đóng gói JSON (Length-Prefixed) và luồng nền nhận dữ liệu."""

from enum import Enum
import json
import queue
import socket
import struct
import threading
import time
from typing import Any, Callable, Dict, List, Optional

try:
    from Code.Client.config import ClientConfig, load_config
except ImportError:
    from config import ClientConfig, load_config


HEADER_FORMAT = "!I"  # 4-byte unsigned int (Big-Endian)
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)


class ConnectionState(str, Enum):
    """Các trạng thái kết nối hiển thị trên giao diện Client."""

    DISCONNECTED = "DISCONNECTED"
    CONNECTING = "CONNECTING"
    CONNECTED = "CONNECTED"
    ERROR = "ERROR"


class NetworkClientError(Exception):
    """Lỗi chung khi giao tiếp TCP phía Client."""


class ConnectionTimeoutError(NetworkClientError):
    """Quá thời gian chờ khi kết nối hoặc đọc/gửi dữ liệu."""


class FrameError(NetworkClientError):
    """Lỗi định dạng gói tin hoặc mất đồng bộ luồng byte."""


class NetworkClient:
    """Quản lý kết nối TCP Socket đến Server và hàng đợi sự kiện cho Desktop Client."""

    def __init__(
        self,
        config: Optional[ClientConfig] = None,
        on_state_change: Optional[Callable[[ConnectionState, str], None]] = None,
    ) -> None:
        self.config = config or load_config()
        self.config.validate()

        self._sock: Optional[socket.socket] = None
        self._send_lock = threading.Lock()
        self._state = ConnectionState.DISCONNECTED
        self._last_error: str = ""
        self._on_state_change = on_state_change

        # Luồng nền nhận dữ liệu + hàng đợi sự kiện thread-safe cho GUI Tkinter
        self.event_queue: "queue.Queue[Dict[str, Any]]" = queue.Queue()
        self._stop_event = threading.Event()
        self._recv_thread: Optional[threading.Thread] = None
        self._heartbeat_thread: Optional[threading.Thread] = None

    @property
    def state(self) -> ConnectionState:
        return self._state

    @property
    def last_error(self) -> str:
        return self._last_error

    @property
    def is_connected(self) -> bool:
        return self._state == ConnectionState.CONNECTED and self._sock is not None

    @property
    def is_receiving(self) -> bool:
        return self._recv_thread is not None and self._recv_thread.is_alive()

    def _set_state(self, new_state: ConnectionState, detail: str = "") -> None:
        self._state = new_state
        if new_state == ConnectionState.ERROR:
            self._last_error = detail
        elif new_state == ConnectionState.CONNECTED:
            self._last_error = ""

        self.event_queue.put({"type": "state", "state": new_state, "detail": detail})
        if self._on_state_change is not None:
            self._on_state_change(new_state, detail)

    def connect(self, host: Optional[str] = None, port: Optional[int] = None) -> None:
        """Mở kết nối TCP đến Server với connect_timeout cấu hình sẵn."""
        target_host = (host if host is not None else self.config.server_host).strip()
        target_port = int(port if port is not None else self.config.server_port)

        if not target_host:
            raise ValueError("Địa chỉ Server (host) không được để trống.")
        if not (1 <= target_port <= 65535):
            raise ValueError("Port phải nằm trong khoảng 1–65535.")

        self.disconnect()
        self._set_state(ConnectionState.CONNECTING, f"Đang kết nối tới {target_host}:{target_port}...")

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.settimeout(self.config.connect_timeout)
            sock.connect((target_host, target_port))
            sock.settimeout(self.config.socket_timeout)
        except socket.timeout as exc:
            self._safe_close_socket(sock)
            msg = f"Hết thời gian kết nối tới {target_host}:{target_port}."
            self._set_state(ConnectionState.ERROR, msg)
            raise ConnectionTimeoutError(msg) from exc
        except OSError as exc:
            self._safe_close_socket(sock)
            msg = f"Không thể kết nối tới {target_host}:{target_port} ({exc})."
            self._set_state(ConnectionState.ERROR, msg)
            raise NetworkClientError(msg) from exc

        self._sock = sock
        self._set_state(ConnectionState.CONNECTED, f"Đã kết nối tới {target_host}:{target_port}.")

    def start_receiving(self, enable_heartbeat: bool = False) -> None:
        """Khởi động luồng nền nhận bản tin từ Server để không làm treo giao diện."""
        if not self.is_connected:
            raise NetworkClientError("Cần kết nối tới Server trước khi bật luồng nhận dữ liệu.")
        if self.is_receiving:
            return

        self._stop_event.clear()
        self._recv_thread = threading.Thread(
            target=self._receive_loop,
            name="ClientRecvThread",
            daemon=True,
        )
        self._recv_thread.start()

        if enable_heartbeat:
            self._heartbeat_thread = threading.Thread(
                target=self._heartbeat_loop,
                name="ClientHeartbeatThread",
                daemon=True,
            )
            self._heartbeat_thread.start()

    def stop_receiving(self, join_timeout: float = 1.0) -> None:
        """Dừng luồng nền nhận dữ liệu và luồng heartbeat."""
        self._stop_event.set()
        current = threading.current_thread()

        if self._recv_thread is not None and self._recv_thread is not current:
            self._recv_thread.join(timeout=join_timeout)
        self._recv_thread = None

        if self._heartbeat_thread is not None and self._heartbeat_thread is not current:
            self._heartbeat_thread.join(timeout=join_timeout)
        self._heartbeat_thread = None

    def poll_event(self) -> Optional[Dict[str, Any]]:
        """Lấy 1 sự kiện từ hàng đợi (non-blocking), trả về None nếu rỗng."""
        try:
            return self.event_queue.get_nowait()
        except queue.Empty:
            return None

    def drain_events(self) -> List[Dict[str, Any]]:
        """Lấy toàn bộ sự kiện đang chờ trong hàng đợi theo đúng thứ tự."""
        events: List[Dict[str, Any]] = []
        while True:
            ev = self.poll_event()
            if ev is None:
                break
            events.append(ev)
        return events

    def send_message(self, action: str, payload: Optional[Dict[str, Any]] = None) -> None:
        """Đóng gói bản tin theo chuẩn 4-byte length prefix + JSON và gửi lên Server."""
        if not action or not isinstance(action, str):
            raise ValueError("action phải là chuỗi khác rỗng.")

        message = {
            "action": action,
            "payload": payload if payload is not None else {},
        }
        self.send_raw(message)

    def send_raw(self, data: Dict[str, Any]) -> None:
        """Gửi một dict JSON qua socket TCP với độ dài gói tin kiểm soát được."""
        if not self.is_connected or self._sock is None:
            raise NetworkClientError("Chưa kết nối tới Server.")

        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        if len(body) == 0 or len(body) > self.config.max_frame_size:
            raise FrameError(
                f"Kích thước bản tin ({len(body)} bytes) vượt quá giới hạn "
                f"{self.config.max_frame_size} bytes."
            )

        frame = struct.pack(HEADER_FORMAT, len(body)) + body

        with self._send_lock:
            try:
                self._sock.sendall(frame)
            except socket.timeout as exc:
                self._handle_connection_failure("Quá thời gian gửi dữ liệu tới Server.")
                raise ConnectionTimeoutError(self._last_error) from exc
            except OSError as exc:
                self._handle_connection_failure(f"Lỗi khi gửi dữ liệu: {exc}")
                raise NetworkClientError(self._last_error) from exc

    def recv_message(self) -> Optional[Dict[str, Any]]:
        """Nhận đủ 1 bản tin JSON hoàn chỉnh từ Server; trả về None nếu Server đóng kết nối."""
        if not self.is_connected or self._sock is None:
            raise NetworkClientError("Chưa kết nối tới Server.")

        header = self._recv_exact(HEADER_SIZE, allow_clean_eof=True)
        if header is None:
            self.disconnect()
            return None

        (length,) = struct.unpack(HEADER_FORMAT, header)
        if length == 0 or length > self.config.max_frame_size:
            self._handle_connection_failure(
                f"Độ dài gói tin không hợp lệ: {length} bytes."
            )
            raise FrameError(self._last_error)

        body = self._recv_exact(length, allow_clean_eof=False)
        if body is None:
            self._handle_connection_failure("Dữ liệu chưa truyền hoàn tất do mất kết nối.")
            raise FrameError(self._last_error)

        try:
            decoded = body.decode("utf-8")
            parsed = json.loads(decoded)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise FrameError(f"Bản tin nhận được không phải JSON UTF-8 hợp lệ: {exc}") from exc

        if not isinstance(parsed, dict):
            raise FrameError("Dữ liệu JSON nhận được phải là một object.")

        return parsed

    def ping(self) -> None:
        """Gửi bản tin PING để duy trì kết nối (heartbeat)."""
        self.send_message("PING", {"timestamp": time.time()})

    def disconnect(self) -> None:
        """Đóng kết nối TCP, dừng luồng nền và giải phóng tài nguyên socket."""
        self._stop_event.set()
        sock = self._sock
        self._sock = None
        if sock is not None:
            self._safe_close_socket(sock)

        self.stop_receiving()

        if self._state != ConnectionState.DISCONNECTED:
            self._set_state(ConnectionState.DISCONNECTED, "Đã ngắt kết nối.")

    def _receive_loop(self) -> None:
        """Vòng lặp chạy trên luồng nền để đọc bản tin từ Server và đẩy vào event_queue."""
        while not self._stop_event.is_set() and self.is_connected:
            was_stopping = self._stop_event.is_set()
            try:
                msg = self.recv_message()
            except ConnectionTimeoutError:
                # Chưa có dữ liệu mới trong khoảng socket_timeout -> tiếp tục chờ nếu chưa dừng
                continue
            except (FrameError, NetworkClientError) as exc:
                if not was_stopping:
                    self.event_queue.put({"type": "error", "error": str(exc)})
                break

            if msg is None:
                if not was_stopping:
                    self.event_queue.put(
                        {"type": "disconnected", "detail": "Server đã đóng kết nối."}
                    )
                break

            self.event_queue.put({"type": "message", "data": msg})

    def _heartbeat_loop(self) -> None:
        """Gửi PING định kỳ theo heartbeat_interval để giữ kết nối sống."""
        interval = self.config.heartbeat_interval
        while not self._stop_event.wait(timeout=interval):
            if not self.is_connected:
                break
            try:
                self.ping()
            except NetworkClientError:
                break

    def _recv_exact(self, num_bytes: int, allow_clean_eof: bool) -> Optional[bytes]:
        """Đọc chính xác num_bytes từ TCP stream để tránh nhận gói tin bị cắt mảnh."""
        sock = self._sock
        if sock is None:
            return None

        chunks = []
        bytes_read = 0

        while bytes_read < num_bytes:
            try:
                chunk = sock.recv(num_bytes - bytes_read)
            except socket.timeout as exc:
                if bytes_read == 0 and allow_clean_eof:
                    raise ConnectionTimeoutError("Hết thời gian chờ dữ liệu từ Server.") from exc
                self._handle_connection_failure("Hết thời gian khi đang nhận dở gói tin.")
                raise ConnectionTimeoutError(self._last_error) from exc
            except OSError as exc:
                if self._stop_event.is_set():
                    return None
                self._handle_connection_failure(f"Mất kết nối tới Server ({exc}).")
                raise NetworkClientError(self._last_error) from exc

            if not chunk:
                return None

            chunks.append(chunk)
            bytes_read += len(chunk)

        return b"".join(chunks)

    def _handle_connection_failure(self, message: str) -> None:
        sock = self._sock
        self._sock = None
        if sock is not None:
            self._safe_close_socket(sock)
        self._set_state(ConnectionState.ERROR, message)

    @staticmethod
    def _safe_close_socket(sock: socket.socket) -> None:
        try:
            sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            sock.close()
        except OSError:
            pass

    def __enter__(self) -> "NetworkClient":
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.disconnect()
