"""Cấu hình mạng, Database và Logging cho TCP Server (đọc từ biến môi trường / file .env)."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Dict, Optional

try:
    from Code.Shared.constants import (
        DEFAULT_BACKLOG,
        DEFAULT_CLIENT_IDLE_TIMEOUT,
        DEFAULT_GAME_DURATION_SECONDS,
        DEFAULT_MAX_CLIENTS,
        DEFAULT_MAX_FRAME_SIZE,
        DEFAULT_SERVER_HOST,
        DEFAULT_SERVER_PORT,
        ROOM_CODE_LENGTH,
    )
except ImportError:
    from Shared.constants import (
        DEFAULT_BACKLOG,
        DEFAULT_CLIENT_IDLE_TIMEOUT,
        DEFAULT_GAME_DURATION_SECONDS,
        DEFAULT_MAX_CLIENTS,
        DEFAULT_MAX_FRAME_SIZE,
        DEFAULT_SERVER_HOST,
        DEFAULT_SERVER_PORT,
        ROOM_CODE_LENGTH,
    )


DEFAULT_DB_HOST = "localhost"
DEFAULT_DB_PORT = 3306
DEFAULT_DB_USER = "root"
DEFAULT_DB_PASSWORD = ""
DEFAULT_DB_NAME = "sudoku_db"
DEFAULT_LOG_LEVEL = "INFO"
DEFAULT_LOG_DIR = "logs"

_VALID_LOG_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"})


@dataclass(frozen=True)
class ServerConfig:
    """Lưu trữ và kiểm tra toàn bộ tham số cấu hình của TCP Server."""

    host: str = DEFAULT_SERVER_HOST
    port: int = DEFAULT_SERVER_PORT
    backlog: int = DEFAULT_BACKLOG
    max_clients: int = DEFAULT_MAX_CLIENTS
    client_idle_timeout: float = DEFAULT_CLIENT_IDLE_TIMEOUT
    max_frame_size: int = DEFAULT_MAX_FRAME_SIZE
    default_game_duration: int = DEFAULT_GAME_DURATION_SECONDS
    room_code_length: int = ROOM_CODE_LENGTH

    db_host: str = DEFAULT_DB_HOST
    db_port: int = DEFAULT_DB_PORT
    db_user: str = DEFAULT_DB_USER
    db_password: str = DEFAULT_DB_PASSWORD
    db_name: str = DEFAULT_DB_NAME

    log_level: str = DEFAULT_LOG_LEVEL
    log_dir: str = DEFAULT_LOG_DIR

    def validate(self) -> None:
        """Kiểm tra tính hợp lệ của toàn bộ cấu hình Server."""
        if not self.host or not self.host.strip():
            raise ValueError("SERVER_HOST không được để trống.")
        if not (1 <= self.port <= 65535):
            raise ValueError("SERVER_PORT phải nằm trong khoảng 1–65535.")
        if self.backlog < 1:
            raise ValueError("SERVER_BACKLOG phải lớn hơn hoặc bằng 1.")
        if self.max_clients < 2:
            raise ValueError("MAX_CLIENTS phải lớn hơn hoặc bằng 2.")
        if self.client_idle_timeout <= 0:
            raise ValueError("CLIENT_IDLE_TIMEOUT phải lớn hơn 0.")
        if self.max_frame_size <= 0:
            raise ValueError("MAX_FRAME_SIZE phải lớn hơn 0.")
        if self.default_game_duration <= 0:
            raise ValueError("DEFAULT_GAME_DURATION phải lớn hơn 0.")
        if self.room_code_length < 4:
            raise ValueError("ROOM_CODE_LENGTH phải lớn hơn hoặc bằng 4.")
        if not self.db_host or not self.db_host.strip():
            raise ValueError("DB_HOST không được để trống.")
        if not (1 <= self.db_port <= 65535):
            raise ValueError("DB_PORT phải nằm trong khoảng 1–65535.")
        if not self.db_user or not self.db_user.strip():
            raise ValueError("DB_USER không được để trống.")
        if not self.db_name or not self.db_name.strip():
            raise ValueError("DB_NAME không được để trống.")
        if self.log_level.strip().upper() not in _VALID_LOG_LEVELS:
            raise ValueError("LOG_LEVEL phải là một trong DEBUG, INFO, WARNING, ERROR, CRITICAL.")


def _parse_env_file(env_path: Path) -> Dict[str, str]:
    """Đọc file .env bằng thư viện chuẩn (fallback khi chưa cài python-dotenv)."""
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


def _get_env_value(
    key: str,
    file_values: Dict[str, str],
    default: str,
    allow_empty: bool = False,
) -> str:
    """Ưu tiên biến môi trường hệ thống, sau đó đến file .env, cuối cùng là mặc định."""
    if key in os.environ:
        env_val = os.environ[key].strip()
        if env_val != "" or allow_empty:
            return env_val
    if key in file_values:
        file_val = file_values[key]
        if file_val != "" or allow_empty:
            return file_val
    return default


def load_config(env_path: Optional[Path] = None) -> ServerConfig:
    """Nạp và kiểm tra cấu hình Server từ file .env và biến môi trường."""
    target_path = Path(env_path) if env_path else Path(__file__).resolve().parent / ".env"

    try:
        from dotenv import dotenv_values  # type: ignore

        raw_dict = dotenv_values(target_path) if target_path.is_file() else {}
        file_values = {k: str(v) for k, v in raw_dict.items() if v is not None}
    except ImportError:
        file_values = _parse_env_file(target_path)

    try:
        config = ServerConfig(
            host=_get_env_value("SERVER_HOST", file_values, DEFAULT_SERVER_HOST),
            port=int(_get_env_value("SERVER_PORT", file_values, str(DEFAULT_SERVER_PORT))),
            backlog=int(_get_env_value("SERVER_BACKLOG", file_values, str(DEFAULT_BACKLOG))),
            max_clients=int(_get_env_value("MAX_CLIENTS", file_values, str(DEFAULT_MAX_CLIENTS))),
            client_idle_timeout=float(
                _get_env_value(
                    "CLIENT_IDLE_TIMEOUT", file_values, str(DEFAULT_CLIENT_IDLE_TIMEOUT)
                )
            ),
            max_frame_size=int(
                _get_env_value("MAX_FRAME_SIZE", file_values, str(DEFAULT_MAX_FRAME_SIZE))
            ),
            default_game_duration=int(
                _get_env_value(
                    "DEFAULT_GAME_DURATION",
                    file_values,
                    str(DEFAULT_GAME_DURATION_SECONDS),
                )
            ),
            room_code_length=int(
                _get_env_value("ROOM_CODE_LENGTH", file_values, str(ROOM_CODE_LENGTH))
            ),
            db_host=_get_env_value("DB_HOST", file_values, DEFAULT_DB_HOST),
            db_port=int(_get_env_value("DB_PORT", file_values, str(DEFAULT_DB_PORT))),
            db_user=_get_env_value("DB_USER", file_values, DEFAULT_DB_USER),
            db_password=_get_env_value(
                "DB_PASSWORD", file_values, DEFAULT_DB_PASSWORD, allow_empty=True
            ),
            db_name=_get_env_value("DB_NAME", file_values, DEFAULT_DB_NAME),
            log_level=_get_env_value("LOG_LEVEL", file_values, DEFAULT_LOG_LEVEL).upper(),
            log_dir=_get_env_value("LOG_DIR", file_values, DEFAULT_LOG_DIR),
        )
    except ValueError as exc:
        raise ValueError(f"Cấu hình Server không hợp lệ: {exc}") from exc

    config.validate()
    return config
