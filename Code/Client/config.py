"""Cấu hình mạng cho Desktop Client (đọc từ biến môi trường / file .env)."""

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Dict, Optional


DEFAULT_SERVER_HOST = "127.0.0.1"
DEFAULT_SERVER_PORT = 5050
DEFAULT_CONNECT_TIMEOUT = 5.0
DEFAULT_SOCKET_TIMEOUT = 30.0
DEFAULT_HEARTBEAT_INTERVAL = 15.0
DEFAULT_MAX_FRAME_SIZE = 65536  # 64 KB


@dataclass(frozen=True)
class ClientConfig:
    """Lưu trữ các tham số kết nối mạng của Client."""

    server_host: str = DEFAULT_SERVER_HOST
    server_port: int = DEFAULT_SERVER_PORT
    connect_timeout: float = DEFAULT_CONNECT_TIMEOUT
    socket_timeout: float = DEFAULT_SOCKET_TIMEOUT
    heartbeat_interval: float = DEFAULT_HEARTBEAT_INTERVAL
    max_frame_size: int = DEFAULT_MAX_FRAME_SIZE

    def validate(self) -> None:
        """Kiểm tra tính hợp lệ của cấu hình trước khi dùng."""
        if not self.server_host or not self.server_host.strip():
            raise ValueError("SERVER_HOST không được để trống.")
        if not (1 <= self.server_port <= 65535):
            raise ValueError("SERVER_PORT phải nằm trong khoảng 1–65535.")
        if self.connect_timeout <= 0:
            raise ValueError("CONNECT_TIMEOUT phải lớn hơn 0.")
        if self.socket_timeout <= 0:
            raise ValueError("SOCKET_TIMEOUT phải lớn hơn 0.")
        if self.heartbeat_interval <= 0:
            raise ValueError("HEARTBEAT_INTERVAL phải lớn hơn 0.")
        if self.max_frame_size <= 0:
            raise ValueError("MAX_FRAME_SIZE phải lớn hơn 0.")


def _parse_env_file(env_path: Path) -> Dict[str, str]:
    """Đọc file .env đơn giản bằng thư viện chuẩn (fallback khi chưa cài python-dotenv)."""
    values: Dict[str, str] = {}
    if not env_path.is_file():
        return values

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key:
            values[key] = val
    return values


def _get_env_value(key: str, file_values: Dict[str, str], default: str) -> str:
    """Ưu tiên biến môi trường hệ thống, sau đó đến file .env, cuối cùng là mặc định."""
    if key in os.environ and os.environ[key].strip() != "":
        return os.environ[key].strip()
    if key in file_values and file_values[key] != "":
        return file_values[key]
    return default


def load_config(env_path: Optional[Path] = None) -> ClientConfig:
    """Nạp và kiểm tra cấu hình Client từ file .env và biến môi trường."""
    target_path = Path(env_path) if env_path else Path(__file__).resolve().parent / ".env"

    try:
        from dotenv import dotenv_values  # type: ignore

        raw_dict = dotenv_values(target_path) if target_path.is_file() else {}
        file_values = {k: str(v) for k, v in raw_dict.items() if v is not None}
    except ImportError:
        file_values = _parse_env_file(target_path)

    try:
        config = ClientConfig(
            server_host=_get_env_value("SERVER_HOST", file_values, DEFAULT_SERVER_HOST),
            server_port=int(_get_env_value("SERVER_PORT", file_values, str(DEFAULT_SERVER_PORT))),
            connect_timeout=float(
                _get_env_value("CONNECT_TIMEOUT", file_values, str(DEFAULT_CONNECT_TIMEOUT))
            ),
            socket_timeout=float(
                _get_env_value("SOCKET_TIMEOUT", file_values, str(DEFAULT_SOCKET_TIMEOUT))
            ),
            heartbeat_interval=float(
                _get_env_value("HEARTBEAT_INTERVAL", file_values, str(DEFAULT_HEARTBEAT_INTERVAL))
            ),
            max_frame_size=int(
                _get_env_value("MAX_FRAME_SIZE", file_values, str(DEFAULT_MAX_FRAME_SIZE))
            ),
        )
    except ValueError as exc:
        raise ValueError(f"Cấu hình Client không hợp lệ: {exc}") from exc

    config.validate()
    return config
