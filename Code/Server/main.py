"""Điểm khởi chạy chính của TCP Server cho Online Multiplayer Sudoku."""

from __future__ import annotations

import logging
from pathlib import Path
import signal
import sys
from typing import Optional

# Đảm bảo import được cả khi chạy `python Code/Server/main.py` hoặc `python main.py`
_SERVER_DIR = Path(__file__).resolve().parent
_CODE_DIR = _SERVER_DIR.parent
_REPO_ROOT = _CODE_DIR.parent
for _path in (str(_REPO_ROOT), str(_CODE_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

try:
    from Code.Server.config import ServerConfig, load_config
    from Code.Server.logger import LogEvent, get_logger, log_event, log_exception, setup_logging
    from Code.Server.server import TCPServer
except ImportError:
    from config import ServerConfig, load_config
    from logger import LogEvent, get_logger, log_event, log_exception, setup_logging
    from server import TCPServer


def _resolve_log_dir(log_dir: str) -> Path:
    """Đưa đường dẫn log tương đối về thư mục Code/Server/."""
    candidate = Path(log_dir)
    if candidate.is_absolute():
        return candidate
    return _SERVER_DIR / candidate


def _register_signal_handlers(server: TCPServer, logger: logging.Logger) -> None:
    """Đăng ký SIGINT/SIGTERM để tắt Server êm (graceful shutdown)."""
    def _handle_shutdown(signum: int, _frame: Optional[object]) -> None:
        log_event(logger, logging.INFO, LogEvent.SERVER_STOP, signal=signum)
        server.stop()

    for sig_name in ("SIGINT", "SIGTERM"):
        sig = getattr(signal, sig_name, None)
        if sig is None:
            continue
        try:
            signal.signal(sig, _handle_shutdown)
        except ValueError:
            # Bỏ qua nếu hàm không được gọi từ MainThread (vd trong unit test)
            pass


def main(config: Optional[ServerConfig] = None) -> int:
    """Khởi tạo cấu hình, hệ thống log và chạy TCP Server."""
    cfg = config or load_config()
    setup_logging(level=cfg.log_level, log_dir=_resolve_log_dir(cfg.log_dir))
    logger = get_logger("main")

    server = TCPServer(config=cfg)
    _register_signal_handlers(server, logger)

    try:
        server.start()
        server.serve_forever()
        return 0
    except KeyboardInterrupt:
        log_event(logger, logging.INFO, LogEvent.SERVER_STOP, reason="keyboard_interrupt")
        return 0
    except OSError as exc:
        log_event(
            logger,
            logging.ERROR,
            LogEvent.SOCKET_ERROR,
            phase="startup",
            error=str(exc),
        )
        return 1
    except Exception:
        log_exception(logger, phase="main")
        return 1
    finally:
        server.stop()


if __name__ == "__main__":
    raise SystemExit(main())
