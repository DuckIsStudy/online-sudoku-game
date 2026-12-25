"""Khung kết nối TCP Client có timeout và đóng gói bản tin JSON (Length-Prefixed)."""

from enum import Enum
import json
import socket
import struct
import threading
import time
from typing import Any, Callable, Dict, Optional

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
    """Quản lý kết nối TCP Socket đến Server cho Desktop Client."""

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

    @property
    def state(self) -> ConnectionState:
        return self._state

    @property
    def last_error(self) -> str:
        return self._last_error

    @property
    def is_connected(self) -> bool:
        return self._state == ConnectionState.CONNECTED and self._sock is not None

    def _set_state(self, new_state: ConnectionState, detail: str = "") -> None:
        self._state = new_state
        if new_state == ConnectionState.ERROR:
            self._last_error = detail
        elif new_state == ConnectionState.CONNECTED:
            self._last_error = ""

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

        # Đảm bảo đóng kết nối cũ (nếu có) trước khi mở kết nối mới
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
        """Đóng kết nối TCP và giải phóng tài nguyên socket (an toàn khi gọi nhiều lần)."""
        sock = self._sock
        self._sock = None
        if sock is not None:
            self._safe_close_socket(sock)

        if self._state != ConnectionState.DISCONNECTED:
            self._set_state(ConnectionState.DISCONNECTED, "Đã ngắt kết nối.")

    def _recv_exact(self, num_bytes: int, allow_clean_eof: bool) -> Optional[bytes]:
        """Đọc chính xác num_bytes từ TCP stream để tránh nhận gói tin bị cắt mảnh."""
        assert self._sock is not None
        chunks = []
        bytes_read = 0

        while bytes_read < num_bytes:
            try:
                chunk = self._sock.recv(num_bytes - bytes_read)
            except socket.timeout as exc:
                # Chỉ giữ kết nối nếu chưa đọc dở byte nào của frame hiện tại
                if bytes_read == 0 and allow_clean_eof:
                    raise ConnectionTimeoutError("Hết thời gian chờ dữ liệu từ Server.") from exc
                self._handle_connection_failure("Hết thời gian khi đang nhận dở gói tin.")
                raise ConnectionTimeoutError(self._last_error) from exc
            except OSError as exc:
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
