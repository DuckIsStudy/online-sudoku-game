"""Điểm khởi chạy ứng dụng Desktop Client (Online Multiplayer Sudoku)."""

import sys
from pathlib import Path

# Đảm bảo import hoạt động khi chạy trực tiếp `python main.py` trong Code/Client hoặc từ gốc repo
CURRENT_DIR = Path(__file__).resolve().parent
REPO_ROOT = CURRENT_DIR.parent.parent
for path_str in (str(REPO_ROOT), str(CURRENT_DIR)):
    if path_str not in sys.path:
        sys.path.insert(0, path_str)

try:
    from Code.Client.config import load_config
    from Code.Client.ui.app_window import AppWindow
except ImportError:
    from config import load_config
    from ui.app_window import AppWindow


def main() -> None:
    """Nạp cấu hình mạng từ .env và khởi động cửa sổ giao diện Client."""
    config = load_config()
    app = AppWindow(config=config)
    app.mainloop()


if __name__ == "__main__":
    main()
