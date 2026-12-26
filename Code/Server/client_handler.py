"""
Code/Server/client_handler.py

Xử lý một Client trên một luồng riêng (Tuần 2: vòng lặp nhận/phản hồi bản tin,
kiểm tra JSON hợp lệ, PING/PONG).

Khung bản tin (length-prefixed framing):
    [4 byte độ dài, unsigned 32-bit big-endian][payload JSON UTF-8]

Bản tin Client gửi lên:   {"action": "<TEN>", "payload": {...}}
Bản tin lỗi Server trả:    {"action": "ERROR", "payload": {"code": 1001, "name": "INVALID_JSON", "message": "..."}}
Mã lỗi: xem Extra/docs/error_codes_and_validation.md

Nguyên tắc: lỗi của một Client chỉ ảnh hưởng đúng Client đó, Server luôn chạy tiếp.

"""
from __future__ import annotations

import enum
import json
import logging
import math
import socket
import struct
import threading
import time
from typing import Any, Callable, Optional

from logger import LogEvent, format_addr, get_logger, log_event, log_exception

log = get_logger("client_handler")

# ---------------------------------------------------------------------------
# Cấu hình tạm. Khi leader chốt Shared/constants.py và Shared/protocol.py thì
# chuyển các hằng số này sang đó và import lại (chỉ phải sửa phần này).
# ---------------------------------------------------------------------------
HEADER_FORMAT = ">I"                      # 4 byte, unsigned 32-bit, big-endian
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)
MAX_FRAME_SIZE = 64 * 1024                # 64 KB
CLIENT_IDLE_TIMEOUT = 60.0                # giây; Client nên gửi PING mỗi 15 giây
CLIENT_ACTIONS = frozenset({"CREATE_ROOM", "JOIN_ROOM", "PLAYER_MOVE", "FORFEIT", "PING"})


class ErrorCode(enum.IntEnum):
    """Bảng mã lỗi (khớp Extra/docs/error_codes_and_validation.md)."""
    INVALID_JSON = 1001
    INVALID_ENCODING = 1002
    MISSING_FIELD = 1003
    UNKNOWN_ACTION = 1004
    INVALID_FIELD_TYPE = 1005
    INVALID_FRAME_LENGTH = 1006
    MESSAGE_TOO_FREQUENT = 1007
    ROOM_NOT_FOUND = 2001
    ROOM_FULL = 2002
    INVALID_ROOM_CODE = 2003
    ALREADY_IN_ROOM = 2004
    NOT_IN_ROOM = 2005
    INVALID_NICKNAME = 2006
    GAME_NOT_STARTED = 3001
    GAME_ALREADY_FINISHED = 3002
    CELL_OUT_OF_RANGE = 3003
    VALUE_OUT_OF_RANGE = 3004
    CELL_IS_FIXED = 3005
    INTERNAL_ERROR = 9001
    IDLE_TIMEOUT = 9002
    SERVER_SHUTTING_DOWN = 9003


_DEFAULT_MESSAGES = {
    ErrorCode.INVALID_JSON: "Bản tin phải là một JSON object hợp lệ",
    ErrorCode.INVALID_ENCODING: "Bản tin phải được mã hóa UTF-8",
    ErrorCode.MISSING_FIELD: "Thiếu trường bắt buộc",
    ErrorCode.UNKNOWN_ACTION: "Action không được hỗ trợ",
    ErrorCode.INVALID_FIELD_TYPE: "Sai kiểu dữ liệu của trường",
    ErrorCode.INVALID_FRAME_LENGTH: "Độ dài frame không hợp lệ",
    ErrorCode.INTERNAL_ERROR: "Lỗi nội bộ của Server",
    ErrorCode.IDLE_TIMEOUT: "Quá thời gian không hoạt động",
    ErrorCode.SERVER_SHUTTING_DOWN: "Server đang tắt",
}

Dispatcher = Callable[["ClientHandler", str, dict], None]
CloseCallback = Callable[["ClientHandler"], None]


class ProtocolError(Exception):
    """Lỗi do dữ liệu Client gửi lên. Handler sẽ trả ERROR tương ứng cho Client."""

    def __init__(self, code: ErrorCode, message: Optional[str] = None, close: bool = False):
        self.code = ErrorCode(code)
        self.message = message or _DEFAULT_MESSAGES.get(self.code, self.code.name)
        self.close = close
        super().__init__(f"{self.code.name}: {self.message}")


class InvalidFrameError(ValueError):
    """Header độ dài bằng 0 hoặc vượt MAX_FRAME_SIZE: luồng byte không còn đồng bộ."""


# ---------------------------------------------------------------------------
# Đọc / ghi frame
# ---------------------------------------------------------------------------
def _recv_exact(sock: socket.socket, size: int, at_boundary: bool) -> Optional[bytes]:
    """Đọc đúng `size` byte (TCP có thể chia nhỏ dữ liệu nên phải lặp).

    Trả None nếu Client đóng kết nối sạch ở ranh giới frame (EOF).
    Đóng giữa chừng một frame thì raise ConnectionResetError.
    """
    chunks = []
    remaining = size
    while remaining:
        chunk = sock.recv(remaining)
        if not chunk:
            if at_boundary and remaining == size:
                return None
            raise ConnectionResetError("Kết nối đóng giữa chừng khi đang đọc frame")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def recv_frame(sock: socket.socket) -> Optional[bytes]:
    """Đọc một frame, trả payload thô. None nếu Client đã đóng kết nối."""
    header = _recv_exact(sock, HEADER_SIZE, at_boundary=True)
    if header is None:
        return None
    (length,) = struct.unpack(HEADER_FORMAT, header)
    if length == 0 or length > MAX_FRAME_SIZE:
        raise InvalidFrameError(f"độ dài frame = {length}")
    return _recv_exact(sock, length, at_boundary=False)


def encode_frame(message: dict) -> bytes:
    body = json.dumps(message, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return struct.pack(HEADER_FORMAT, len(body)) + body


# ---------------------------------------------------------------------------
# Kiểm tra bản tin
# ---------------------------------------------------------------------------
def _is_number(value: Any) -> bool:
    """Số thực/nguyên hữu hạn; loại bool (True/False là kiểu con của int trong Python)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def parse_message(raw: bytes) -> tuple[str, dict]:
    """Kiểm tra khung bản tin, trả (action, payload) hoặc raise ProtocolError."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise ProtocolError(ErrorCode.INVALID_ENCODING) from None

    try:
        data = json.loads(text)
    except (ValueError, RecursionError):
        raise ProtocolError(ErrorCode.INVALID_JSON) from None
    if not isinstance(data, dict):
        raise ProtocolError(ErrorCode.INVALID_JSON, "Bản tin phải là một JSON object")

    if "action" not in data:
        raise ProtocolError(ErrorCode.MISSING_FIELD, "Thiếu trường action")
    action = data["action"]
    if not isinstance(action, str):
        raise ProtocolError(ErrorCode.INVALID_FIELD_TYPE, "action phải là chuỗi")
    if action not in CLIENT_ACTIONS:
        raise ProtocolError(ErrorCode.UNKNOWN_ACTION)

    if "payload" not in data:
        raise ProtocolError(ErrorCode.MISSING_FIELD, "Thiếu trường payload")
    payload = data["payload"]
    if not isinstance(payload, dict):
        raise ProtocolError(ErrorCode.INVALID_FIELD_TYPE, "payload phải là JSON object")
    return action, payload


# ---------------------------------------------------------------------------
# Handler
# ---------------------------------------------------------------------------
class ClientHandler(threading.Thread):
    """Phục vụ một Client: nhận bản tin, kiểm tra, trả lời, dọn dẹp khi kết thúc."""

    def __init__(
        self,
        sock: socket.socket,
        addr: Any,
        dispatcher: Optional[Dispatcher] = None,
        on_close: Optional[CloseCallback] = None,
        idle_timeout: Optional[float] = None,
    ):
        self.addr_str = format_addr(addr)
        super().__init__(name=f"client-{self.addr_str}", daemon=True)
        self.sock = sock
        self.addr = addr
        self.dispatcher = dispatcher
        self.on_close = on_close
        self.idle_timeout = CLIENT_IDLE_TIMEOUT if idle_timeout is None else idle_timeout
        # Trạng thái dành cho room_manager gắn vào sau này
        self.nickname: Optional[str] = None
        self.room_code: Optional[str] = None

        self._send_lock = threading.Lock()
        self._cleanup_lock = threading.Lock()
        self._cleaned = False
        self._stopping = threading.Event()
        self._stop_done = threading.Event()

    # -- Gửi -----------------------------------------------------------------
    def send_message(self, action: str, payload: Optional[dict] = None) -> None:
        """Gửi một bản tin cho Client. An toàn khi gọi từ nhiều luồng; raise OSError nếu socket hỏng."""
        frame = encode_frame({"action": action, "payload": payload or {}})
        with self._send_lock:
            self.sock.sendall(frame)

    def send_error(self, code: ErrorCode, message: Optional[str] = None, best_effort: bool = False) -> None:
        """Gửi ERROR cho Client. best_effort=True: socket chết thì chỉ ghi log, không raise."""
        code = ErrorCode(code)
        payload = {
            "code": int(code),
            "name": code.name,
            "message": message or _DEFAULT_MESSAGES.get(code, code.name),
        }
        try:
            self.send_message("ERROR", payload)
        except OSError as exc:
            if not best_effort:
                raise
            log_event(log, logging.DEBUG, LogEvent.SOCKET_ERROR,
                      addr=self.addr_str, during="send_error", error=type(exc).__name__)

    # -- Vòng lặp chính ---------------------------------------------------------
    def run(self) -> None:
        self.handle()

    def handle(self) -> None:
        reason = "closed"
        log_event(log, logging.INFO, LogEvent.CLIENT_CONNECTED, addr=self.addr_str)
        try:
            self.sock.settimeout(self.idle_timeout)
            while not self._stopping.is_set():
                try:
                    raw = recv_frame(self.sock)
                except InvalidFrameError as exc:
                    reason = "invalid_frame"
                    self._reject(ProtocolError(ErrorCode.INVALID_FRAME_LENGTH, close=True), detail=str(exc))
                    break
                if raw is None:
                    reason = "eof"
                    break

                try:
                    action, payload = parse_message(raw)
                    self._dispatch(action, payload)
                except ProtocolError as err:
                    self._reject(err)
                    if err.close:
                        reason = "protocol_error"
                        break
        except TimeoutError:  # phải đứng trước OSError vì TimeoutError là lớp con của OSError
            reason = "idle_timeout"
            log_event(log, logging.WARNING, LogEvent.CLIENT_TIMEOUT,
                      addr=self.addr_str, timeout=self.idle_timeout)
            self.send_error(ErrorCode.IDLE_TIMEOUT, best_effort=True)
        except OSError as exc:  # ConnectionReset/BrokenPipe/Aborted...
            reason = "socket_error"
            log_event(log, logging.WARNING, LogEvent.SOCKET_ERROR,
                      addr=self.addr_str, error=type(exc).__name__)
        except Exception:
            reason = "internal_error"
            log_exception(log, addr=self.addr_str)
            self.send_error(ErrorCode.INTERNAL_ERROR, best_effort=True)
        finally:
            if self._stopping.is_set():
                reason = "server_shutdown"
                self._stop_done.wait(1.0)  # đợi stop() gửi xong thông báo rồi mới đóng socket
            self.cleanup()
            log_event(log, logging.INFO, LogEvent.CLIENT_DISCONNECTED, addr=self.addr_str, reason=reason)

    def _dispatch(self, action: str, payload: dict) -> None:
        # Chỉ log tên action: không log payload (có thể chứa nước đi / dữ liệu riêng tư).
        log_event(log, logging.DEBUG, LogEvent.REQUEST_RECEIVED, addr=self.addr_str, action=action)
        if action == "PING":
            self._handle_ping(payload)
            return
        if self.dispatcher is None:
            log_event(log, logging.WARNING, "ACTION_NOT_HANDLED", addr=self.addr_str, action=action)
            self.send_error(ErrorCode.INTERNAL_ERROR, "Chức năng này chưa được triển khai trên Server")
            return
        self.dispatcher(self, action, payload)

    def _handle_ping(self, payload: dict) -> None:
        if "timestamp" not in payload:
            raise ProtocolError(ErrorCode.MISSING_FIELD, "Thiếu trường timestamp")
        timestamp = payload["timestamp"]
        if not _is_number(timestamp):
            raise ProtocolError(ErrorCode.INVALID_FIELD_TYPE, "timestamp phải là số")
        self.send_message("PONG", {"timestamp": timestamp, "server_time": time.time()})

    def _reject(self, err: ProtocolError, detail: Optional[str] = None) -> None:
        event = LogEvent.PROTOCOL_ERROR if int(err.code) < 2000 else LogEvent.VALIDATION_ERROR
        log_event(log, logging.WARNING, event,
                  addr=self.addr_str, code=int(err.code), name=err.code.name, detail=detail)
        self.send_error(err.code, err.message, best_effort=True)

    # -- Kết thúc ---------------------------------------------------------------
    def stop(self) -> None:
        """Yêu cầu dừng Client này (dùng khi Server tắt). Gọi được từ luồng khác."""
        self._stopping.set()
        try:
            self.send_error(ErrorCode.SERVER_SHUTTING_DOWN, best_effort=True)
            self._shutdown_socket()
        finally:
            self._stop_done.set()

    def _shutdown_socket(self) -> None:
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    def cleanup(self) -> None:
        """Đóng socket và báo cho room_manager. Gọi bao nhiêu lần cũng chỉ chạy một lần."""
        with self._cleanup_lock:
            if self._cleaned:
                return
            self._cleaned = True
        self._shutdown_socket()
        try:
            self.sock.close()
        except OSError:
            pass
        if self.on_close is not None:
            try:
                self.on_close(self)
            except Exception:
                log_exception(log, event="ON_CLOSE_FAILED", addr=self.addr_str)
