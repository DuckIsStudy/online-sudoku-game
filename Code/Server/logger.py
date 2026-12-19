from __future__ import annotations

import json
import logging
import os
import re
import sys
import threading
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

LOGGER_NAME = "sudoku"
LOG_FILE_NAME = "server.log"
DEFAULT_LOG_DIR = Path(__file__).resolve().parent / "logs"
DEFAULT_LOG_LEVEL = "INFO"
MAX_LOG_BYTES = 5 * 1024 * 1024  # 5 MB / file
BACKUP_COUNT = 5
MAX_VALUE_LENGTH = 200

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(threadName)s | %(message)s"

# Key nào chứa các từ này sẽ bị che khi ghi log.
_SENSITIVE_KEYS = (
    "password", "passwd", "secret", "token", "api_key", "apikey",
    "private_key", "solution", "db_pass",
)
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")

_setup_lock = threading.Lock()
_configured = False


class LogEvent:
    """Tên sự kiện chuẩn dùng cho `event=...` (thống nhất toàn Server)."""
    SERVER_START = "SERVER_START"
    SERVER_STOP = "SERVER_STOP"
    CLIENT_CONNECTED = "CLIENT_CONNECTED"
    CLIENT_DISCONNECTED = "CLIENT_DISCONNECTED"
    CLIENT_TIMEOUT = "CLIENT_TIMEOUT"
    REQUEST_RECEIVED = "REQUEST_RECEIVED"
    PROTOCOL_ERROR = "PROTOCOL_ERROR"      # JSON hỏng, frame sai, thiếu field...
    VALIDATION_ERROR = "VALIDATION_ERROR"  # dữ liệu sai phạm vi / sai kiểu
    SOCKET_ERROR = "SOCKET_ERROR"          # reset, broken pipe, timeout...
    UNHANDLED_EXCEPTION = "UNHANDLED_EXCEPTION"
    ROOM_CREATED = "ROOM_CREATED"
    PLAYER_JOINED = "PLAYER_JOINED"
    GAME_START = "GAME_START"
    GAME_OVER = "GAME_OVER"


def _resolve_level(level: str | int | None) -> int:
    value = level if level is not None else os.getenv("LOG_LEVEL", DEFAULT_LOG_LEVEL)
    if isinstance(value, int):
        return value
    resolved = getattr(logging, str(value).strip().upper(), None)
    return resolved if isinstance(resolved, int) else logging.INFO


def setup_logging(
    level: str | int | None = None,
    log_dir: str | os.PathLike | None = None,
    console: bool = True,
) -> logging.Logger:
    """Khởi tạo logger gốc `sudoku` (an toàn khi gọi nhiều lần, chỉ cấu hình 1 lần).

    level   : DEBUG/INFO/WARNING/ERROR; mặc định lấy biến môi trường LOG_LEVEL, không có thì INFO.
    log_dir : thư mục chứa log; mặc định biến môi trường LOG_DIR, không có thì Code/Server/logs.
    """
    global _configured
    logger = logging.getLogger(LOGGER_NAME)
    with _setup_lock:
        if _configured:
            return logger

        logger.setLevel(_resolve_level(level))
        logger.propagate = False
        formatter = logging.Formatter(LOG_FORMAT)

        if console:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)

        directory = Path(log_dir or os.getenv("LOG_DIR") or DEFAULT_LOG_DIR)
        try:
            directory.mkdir(parents=True, exist_ok=True)
            file_handler = RotatingFileHandler(
                directory / LOG_FILE_NAME,
                maxBytes=MAX_LOG_BYTES,
                backupCount=BACKUP_COUNT,
                encoding="utf-8",
            )
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        except OSError as exc:
            # Không ghi được file (thiếu quyền, đĩa đầy...) thì vẫn chạy tiếp với console.
            if not logger.handlers:
                logger.addHandler(logging.StreamHandler(sys.stdout))
            logger.warning("event=LOG_FILE_UNAVAILABLE dir=%s error=%s", directory, exc)

        _configured = True
    return logger


def get_logger(component: str) -> logging.Logger:
    """Lấy logger con theo module, ví dụ get_logger("client_handler") -> sudoku.client_handler."""
    return logging.getLogger(f"{LOGGER_NAME}.{component}")


def format_addr(addr: Any) -> str:
    """Đổi địa chỉ socket (host, port) thành 'host:port'."""
    if isinstance(addr, tuple) and len(addr) >= 2:
        return f"{addr[0]}:{addr[1]}"
    return str(addr)


def sanitize_value(value: Any) -> str:
    """Chuẩn hóa 1 giá trị trước khi ghi log: bỏ ký tự điều khiển, cắt ngắn."""
    text = _CONTROL_CHARS.sub(" ", str(value))
    if len(text) > MAX_VALUE_LENGTH:
        text = text[:MAX_VALUE_LENGTH] + "...(truncated)"
    return text


def _is_sensitive(key: str) -> bool:
    lowered = key.lower()
    return any(word in lowered for word in _SENSITIVE_KEYS)


def sanitize_data(data: Any) -> Any:
    """Che các key nhạy cảm trong dict (đệ quy). Dùng khi cần log nguyên payload."""
    if isinstance(data, dict):
        return {k: "***" if _is_sensitive(str(k)) else sanitize_data(v) for k, v in data.items()}
    if isinstance(data, (list, tuple)):
        return f"[{len(data)} items]"
    return data


def _format_field(key: str, value: Any) -> str:
    if _is_sensitive(key):
        text = "***"
    else:
        text = sanitize_value(sanitize_data(value))
    if not text or " " in text or "=" in text:
        text = json.dumps(text, ensure_ascii=False)
    return f"{key}={text}"


def format_event(event: str, **fields: Any) -> str:
    """Tạo chuỗi 'event=TEN key=value ...' theo đúng quy ước log."""
    parts = [f"event={event}"]
    parts.extend(_format_field(k, v) for k, v in fields.items() if v is not None)
    return " ".join(parts)


def log_event(logger: logging.Logger, level: int, event: str, **fields: Any) -> None:
    """Ghi 1 sự kiện có cấu trúc. Dùng thay cho logger.info(f"...") để log đồng nhất."""
    if logger.isEnabledFor(level):
        logger.log(level, format_event(event, **fields))


def log_exception(logger: logging.Logger, event: str = LogEvent.UNHANDLED_EXCEPTION, **fields: Any) -> None:
    """Ghi lỗi kèm stack trace. Gọi bên trong khối `except`."""
    logger.error(format_event(event, **fields), exc_info=True)
