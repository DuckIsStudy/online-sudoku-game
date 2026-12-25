"""Cửa sổ chính Desktop Client (Tkinter) tích hợp thanh trạng thái mạng và điều hướng màn hình."""

import threading
import tkinter as tk
from typing import Any, Callable, Dict, Optional

try:
    from Code.Client.config import ClientConfig, load_config
    from Code.Client.network_client import (
        ConnectionState,
        NetworkClient,
        NetworkClientError,
    )
except ImportError:
    from config import ClientConfig, load_config
    from network_client import (
        ConnectionState,
        NetworkClient,
        NetworkClientError,
    )


STATUS_COLORS = {
    "idle": ("#E2E8F0", "#334155"),       # Xám nhạt - Chưa kết nối
    "pending": ("#FEF3C7", "#92400E"),    # Vàng - Đang kết nối / Đang xử lý
    "success": ("#DCFCE7", "#166534"),    # Xanh lá - Thành công / Đã kết nối
    "error": ("#FEE2E2", "#991B1B"),      # Đỏ - Thất bại / Mất kết nối
}


class _PlaceholderFrame(tk.Frame):
    """Màn hình tạm dùng khi các frame thành viên khác chưa được tích hợp."""

    def __init__(self, parent: tk.Widget, app: "AppWindow", title: str, next_frame: str) -> None:
        super().__init__(parent, bg="#F8FAFC")
        self.app = app

        box = tk.Frame(self, bg="#F8FAFC")
        box.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            box,
            text=title,
            font=("Helvetica", 20, "bold"),
            bg="#F8FAFC",
            fg="#0F172A",
        ).pack(pady=(0, 8))

        tk.Label(
            box,
            text="Màn hình này đang được nhóm hoàn thiện và tích hợp.",
            font=("Helvetica", 11),
            bg="#F8FAFC",
            fg="#475569",
        ).pack(pady=(0, 18))

        tk.Button(
            box,
            text="Quay lại",
            font=("Helvetica", 11, "bold"),
            bg="#2563EB",
            fg="#FFFFFF",
            relief="flat",
            padx=18,
            pady=8,
            cursor="hand2",
            command=lambda: self.app.show_frame(next_frame),
        ).pack()


def _try_import_frame(module_names, class_name: str):
    """Thử import lớp Frame từ package Code.Client.ui hoặc ui nội bộ."""
    for mod_name in module_names:
        try:
            module = __import__(mod_name, fromlist=[class_name])
            cls = getattr(module, class_name, None)
            if cls is not None:
                return cls
        except ImportError:
            continue
    return None


class AppWindow(tk.Tk):
    """Cửa sổ chính quản lý giao diện, trạng thái kết nối và hàng đợi sự kiện TCP."""

    POLL_INTERVAL_MS = 50

    def __init__(self, config: Optional[ClientConfig] = None) -> None:
        super().__init__()

        self.config_data: ClientConfig = config or load_config()
        self.title("Online Multiplayer Sudoku (TCP Client)")
        self.geometry("900x660")
        self.minsize(780, 560)
        self.configure(bg="#F8FAFC")

        # Trạng thái dùng chung giữa các màn hình (tương thích với HomeFrame/LobbyFrame)
        self.state: Dict[str, Any] = {
            "host": self.config_data.server_host,
            "port": self.config_data.server_port,
            "username": "",
            "difficulty": "Easy",
            "room_code": "",
            "players": [],
            "ready": [],
        }

        self.network = NetworkClient(config=self.config_data)
        self._message_handlers: Dict[str, Callable[[Dict[str, Any]], None]] = {}
        self._polling_job: Optional[str] = None
        self._is_closing = False

        # Thanh trạng thái mạng luôn hiển thị ở trên cùng
        self._build_status_bar()

        # Vùng chứa các màn hình (Home, Lobby, Game, Result)
        self.container = tk.Frame(self, bg="#F8FAFC")
        self.container.pack(fill="both", expand=True)
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)

        self.frames: Dict[str, tk.Frame] = {}
        self._init_frames()

        self.show_frame("home")
        self.set_status("Chưa kết nối tới Server", "idle")
        self._schedule_network_poll()

        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_status_bar(self) -> None:
        bar = tk.Frame(self, bg="#E2E8F0", height=34)
        bar.pack(fill="x", side="top")
        bar.pack_propagate(False)

        self.status_badge = tk.Label(
            bar,
            text="● Chưa kết nối",
            font=("Helvetica", 10, "bold"),
            bg="#E2E8F0",
            fg="#334155",
            padx=12,
        )
        self.status_badge.pack(side="left", fill="y")

        self.status_detail = tk.Label(
            bar,
            text="",
            font=("Helvetica", 10),
            bg="#E2E8F0",
            fg="#334155",
        )
        self.status_detail.pack(side="left", padx=(4, 12))

        self.endpoint_label = tk.Label(
            bar,
            text=f"Server: {self.state['host']}:{self.state['port']}",
            font=("Helvetica", 9),
            bg="#E2E8F0",
            fg="#475569",
            padx=12,
        )
        self.endpoint_label.pack(side="right")

        self._status_bar = bar

    def _init_frames(self) -> None:
        specs = [
            ("home", ("Code.Client.ui.home_frame", "ui.home_frame"), "HomeFrame", "Trang chủ Sudoku", "lobby"),
            ("lobby", ("Code.Client.ui.lobby_frame", "ui.lobby_frame"), "LobbyFrame", "Sảnh chờ & Phòng chơi", "home"),
            ("game", ("Code.Client.ui.game_frame", "ui.game_frame"), "GameFrame", "Bảng Sudoku 9×9", "lobby"),
            ("result", ("Code.Client.ui.result_frame", "ui.result_frame"), "ResultFrame", "Kết quả trận đấu", "home"),
        ]

        for key, mod_paths, cls_name, fallback_title, fallback_next in specs:
            frame_cls = _try_import_frame(mod_paths, cls_name)
            if frame_cls is not None:
                try:
                    frame = frame_cls(self.container, self)
                except Exception:
                    frame = _PlaceholderFrame(self.container, self, fallback_title, fallback_next)
            else:
                frame = _PlaceholderFrame(self.container, self, fallback_title, fallback_next)

            frame.grid(row=0, column=0, sticky="nsew")
            self.frames[key] = frame

    def show_frame(self, name: str) -> None:
        """Chuyển đổi màn hình hiển thị theo tên ('home', 'lobby', 'game', 'result')."""
        frame = self.frames.get(name)
        if frame is None:
            raise KeyError(f"Không tìm thấy màn hình '{name}'.")
        frame.tkraise()

    def set_status(self, message: str, level: str = "idle") -> None:
        """Cập nhật thanh trạng thái mạng trên GUI ('idle', 'pending', 'success', 'error')."""
        bg, fg = STATUS_COLORS.get(level, STATUS_COLORS["idle"])
        badge_map = {
            "idle": "● Chưa kết nối",
            "pending": "● Đang xử lý...",
            "success": "● Đã kết nối",
            "error": "● Lỗi / Mất kết nối",
        }
        self._status_bar.configure(bg=bg)
        self.status_badge.configure(text=badge_map.get(level, "● Trạng thái"), bg=bg, fg=fg)
        self.status_detail.configure(text=message, bg=bg, fg=fg)
        self.endpoint_label.configure(
            text=f"Server: {self.state['host']}:{self.state['port']}",
            bg=bg,
            fg=fg,
        )

    def register_message_handler(
        self, frame_name: str, handler: Callable[[Dict[str, Any]], None]
    ) -> None:
        """Đăng ký hàm callback nhận bản tin từ Server cho từng màn hình."""
        self._message_handlers[frame_name] = handler

    def connect_async(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        enable_heartbeat: bool = True,
    ) -> None:
        """Kết nối tới TCP Server trên luồng nền để không làm treo giao diện Tkinter."""
        target_host = (host if host is not None else str(self.state["host"])).strip()
        target_port = int(port if port is not None else self.state["port"])

        self.state["host"] = target_host
        self.state["port"] = target_port
        self.set_status(f"Đang kết nối tới {target_host}:{target_port}...", "pending")

        def worker() -> None:
            try:
                self.network.connect(host=target_host, port=target_port)
                self.network.start_receiving(enable_heartbeat=enable_heartbeat)
            except (ValueError, NetworkClientError) as exc:
                self.network.event_queue.put({"type": "error", "error": str(exc)})

        threading.Thread(target=worker, name="ClientConnectThread", daemon=True).start()

    def _schedule_network_poll(self) -> None:
        if self._is_closing:
            return
        self._poll_network_events()
        self._polling_job = self.after(self.POLL_INTERVAL_MS, self._schedule_network_poll)

    def _poll_network_events(self) -> None:
        """Đọc các sự kiện từ luồng nền và cập nhật giao diện an toàn trên Main Thread."""
        for event in self.network.drain_events():
            ev_type = event.get("type")
            if ev_type == "state":
                conn_state = event.get("state")
                detail = event.get("detail", "")
                if conn_state == ConnectionState.CONNECTING:
                    self.set_status(detail, "pending")
                elif conn_state == ConnectionState.CONNECTED:
                    self.set_status(detail, "success")
                elif conn_state == ConnectionState.ERROR:
                    self.set_status(detail, "error")
                else:
                    self.set_status(detail or "Đã ngắt kết nối", "idle")
            elif ev_type == "error":
                self.set_status(event.get("error", "Lỗi kết nối mạng"), "error")
            elif ev_type == "disconnected":
                self.set_status(event.get("detail", "Mất kết nối tới Server"), "error")
            elif ev_type == "message":
                data = event.get("data", {})
                for handler in list(self._message_handlers.values()):
                    handler(data)

    def on_close(self) -> None:
        """Giải phóng socket và luồng nền trước khi đóng cửa sổ."""
        self._is_closing = True
        if self._polling_job is not None:
            try:
                self.after_cancel(self._polling_job)
            except tk.TclError:
                pass
            self._polling_job = None

        self.network.disconnect()
        self.destroy()
