import tkinter as tk
import threading
from Shared.constants import (
    MSG_CREATE_ROOM,
    MSG_ERROR,
    MSG_GAME_START,
    MSG_JOIN_ROOM,
    MSG_ROOM_CREATED,
    MSG_LOBBY_UPDATE,
    THEME,
)

try:
    from Code.Client.config import load_config
    from Code.Client.network_client import (
        NetworkClient,
        ConnectionTimeoutError,
        NetworkClientError,
    )
except ImportError:
    from Client.config import load_config
    from Client.network_client import (
        NetworkClient,
        ConnectionTimeoutError,
        NetworkClientError,
    )

class LobbyFrame(tk.Frame):

    def __init__(self, parent, app):
        super().__init__(parent, bg=THEME["bg_main"])

        self.app = app

        # Đọc cấu hình từ config.py và file .env.
        self.config_data = load_config()

        # Khởi tạo dữ liệu Lobby.
        self.app.state.setdefault("host", self.config_data.server_host)
        self.app.state.setdefault("port", self.config_data.server_port)
        self.app.state.setdefault("username", "")
        self.app.state.setdefault("room_code", "")
        self.app.state.setdefault("players", [])
        self.app.state.setdefault("room_status", "")

        # Khởi tạo NetworkClient.
        self.net = NetworkClient(config=self.config_data)

        # Quản lý luồng kết nối và nhận dữ liệu.
        self.receive_thread = None
        self._connecting = False

        top = tk.Frame(self, bg=THEME["bg_main"])
        top.pack(fill="x", padx=20, pady=12)

        self._create_home_button(top).pack(side="left")

        box = tk.Frame(self, bg=THEME["bg_main"])
        box.pack(fill="both", expand=True, padx=28, pady=6)

        # CONNECTION ROW
        conn_row = tk.Frame(box, bg=THEME["bg_main"])
        conn_row.pack(fill="x", pady=(0, 12))

        tk.Label(
            conn_row,
            text="Host:",
            font=("Helvetica", 11, "bold"),
            bg=THEME["bg_main"],
            fg=THEME["text_main"],
        ).pack(side="left")

        self.host_entry = tk.Entry(
            conn_row,
            width=14,
            font=("Helvetica", 11),
            bg=THEME["bg_card"],
            fg=THEME["text_main"],
        )
        self.host_entry.insert(0, self.app.state["host"])
        self.host_entry.pack(side="left", padx=(4, 10))

        tk.Label(
            conn_row,
            text="Port:",
            font=("Helvetica", 11, "bold"),
            bg=THEME["bg_main"],
            fg=THEME["text_main"],
        ).pack(side="left")

        self.port_entry = tk.Entry(
            conn_row,
            width=7,
            font=("Helvetica", 11),
            bg=THEME["bg_card"],
            fg=THEME["text_main"],
        )
        self.port_entry.insert(0, str(self.app.state["port"]))
        self.port_entry.pack(side="left", padx=(4, 10))

        tk.Label(
            conn_row,
            text="Name:",
            font=("Helvetica", 11, "bold"),
            bg=THEME["bg_main"],
            fg=THEME["text_main"],
        ).pack(side="left")

        self.name_entry = tk.Entry(
            conn_row,
            width=12,
            font=("Helvetica", 11),
            bg=THEME["bg_card"],
            fg=THEME["text_main"],
        )
        self.name_entry.pack(side="left", padx=(4, 8))

        tk.Button(
            conn_row,
            text="Connect",
            font=("Helvetica", 10, "bold"),
            bg=THEME["btn_primary"],
            fg="#FFFFFF",
            activebackground=THEME["btn_primary_hover"],
            relief="flat",
            padx=12,
            pady=5,
            cursor="hand2",
            command=self.connect_and_login,
        ).pack(side="left")

        # ROOM ROW
        room_row = tk.Frame(box, bg=THEME["bg_main"])
        room_row.pack(fill="x", pady=(4, 12))

        tk.Button(
            room_row,
            text="Create Room",
            font=("Helvetica", 11, "bold"),
            bg=THEME["text_title"],
            fg="#FFFFFF",
            activebackground=THEME["btn_primary_hover"],
            relief="flat",
            padx=14,
            pady=6,
            cursor="hand2",
            command=self.create_room,
        ).pack(side="left", padx=(0, 14))

        tk.Label(
            room_row,
            text="Room Code:",
            font=("Helvetica", 11),
            bg=THEME["bg_main"],
            fg=THEME["text_main"],
        ).pack(side="left")

        self.code_entry = tk.Entry(
            room_row,
            width=8,
            font=("Helvetica", 11),
            bg=THEME["bg_card"],
            fg=THEME["text_main"],
        )
        self.code_entry.pack(side="left", padx=(4, 8))

        tk.Button(
            room_row,
            text="Join Room",
            font=("Helvetica", 11, "bold"),
            bg=THEME["btn_secondary"],
            fg=THEME["text_title"],
            activebackground=THEME["btn_secondary_hover"],
            relief="flat",
            padx=14,
            pady=6,
            cursor="hand2",
            command=self.join_room,
        ).pack(side="left")

        # ROOM INFORMATION
        self.room_info = tk.Label(
            box,
            text="Not in a room",
            font=("Helvetica", 12, "bold"),
            bg=THEME["bg_card"],
            fg=THEME["text_main"],
            relief="solid",
            bd=1,
            anchor="w",
            justify="left",
            padx=14,
            pady=14,
        )
        self.room_info.pack(fill="x", pady=(4, 12))

        # STATUS
        self.status_lbl = tk.Label(
            box,
            text="",
            font=("Helvetica", 10),
            bg=THEME["bg_main"],
            fg=THEME["error"],
        )
        self.status_lbl.pack(pady=(0, 10))

    # HOME BUTTON
    def _create_home_button(self, parent):
        """Tạo nút Home hình tròn."""

        size = 42

        canvas = tk.Canvas(
            parent,
            width=size,
            height=size,
            bg=THEME["bg_main"],
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )

        circle = canvas.create_oval(
            2, 2, size - 2, size - 2,
            fill=THEME["btn_secondary"],
            outline=THEME["border"],
            width=1.5,
        )

        canvas.create_polygon(
            21, 10,
            10, 20,
            32, 20,
            fill=THEME["text_title"],
            outline=THEME["text_title"],
        )

        canvas.create_rectangle(
            14, 20, 28, 30,
            fill=THEME["text_title"],
            outline=THEME["text_title"],
        )

        door = canvas.create_rectangle(
            19, 24, 23, 30,
            fill=THEME["btn_secondary"],
            outline=THEME["btn_secondary"],
        )

        def set_bg(color):
            canvas.itemconfig(circle, fill=color)
            canvas.itemconfig(door, fill=color, outline=color)

        def on_release(event):
            in_bounds = 0 <= event.x <= size and 0 <= event.y <= size

            set_bg(
                THEME["btn_secondary_hover"]
                if in_bounds
                else THEME["btn_secondary"]
            )

            if in_bounds:
                self.app.show_frame("home")

        canvas.bind(
            "<Enter>",
            lambda _e: set_bg(THEME["btn_secondary_hover"])
        )
        canvas.bind(
            "<Leave>",
            lambda _e: set_bg(THEME["btn_secondary"])
        )
        canvas.bind(
            "<Button-1>",
            lambda _e: set_bg(THEME["bg_selected"])
        )
        canvas.bind("<ButtonRelease-1>", on_release)

        return canvas

    # NETWORK CONNECTION
    def connect_and_login(self):
        """Kết nối TCP Server."""

        if self.net.is_connected or self._connecting:
            self.status_lbl.config(
                text="Already connected or connecting.",
                fg=THEME["text_muted"],
            )
            return

        host = (
            self.host_entry.get().strip()
            or self.config_data.server_host
        )

        try:
            port = int(
                self.port_entry.get().strip()
                or str(self.config_data.server_port)
            )

            if not 1 <= port <= 65535:
                raise ValueError

        except ValueError:
            self.status_lbl.config(
                text="Port must be between 1 and 65535.",
                fg=THEME["error"],
            )
            return

        name = self.name_entry.get().strip()

        if not name:
            self.status_lbl.config(
                text="Enter a player name first.",
                fg=THEME["error"],
            )
            return

        self.app.state["host"] = host
        self.app.state["port"] = port
        self.app.state["username"] = name

        self._connecting = True

        self.status_lbl.config(
            text="Connecting...",
            fg=THEME["text_muted"],
        )

        threading.Thread(
            target=self._connect_worker,
            args=(host, port),
            daemon=True,
        ).start()

    def _connect_worker(self, host, port):
        """Kết nối TCP trong luồng phụ."""

        try:
            self.net.connect(host, port)

            self.receive_thread = threading.Thread(
                target=self._receive_loop,
                daemon=True,
            )
            self.receive_thread.start()

            self.after(
                0,
                lambda: self.status_lbl.config(
                    text="Connected to server.",
                    fg=THEME["success"],
                ),
            )

        except Exception as exc:
            self.after(
                0,
                lambda error=str(exc): self.status_lbl.config(
                    text=f"Connection failed: {error}",
                    fg=THEME["error"],
                ),
            )

        finally:
            self._connecting = False

    # RECEIVE MESSAGE
    def _receive_loop(self):
        """Nhận message từ Server."""

        while self.net.is_connected:

            try:
                msg = self.net.recv_message()

                if msg is None:
                    self.after(
                        0,
                        lambda: self.status_lbl.config(
                            text="Server disconnected.",
                            fg=THEME["error"],
                        ),
                    )
                    break

                # Đưa message về luồng chính để cập nhật Tkinter.
                self.after(0, self.on_net_message, msg)

            except ConnectionTimeoutError:
                continue

            except (NetworkClientError, OSError) as exc:
                self.after(
                    0,
                    lambda error=str(exc): self.status_lbl.config(
                        text=f"Network error: {error}",
                        fg=THEME["error"],
                    ),
                )
                break

    # CREATE ROOM
    def create_room(self):
        """Gửi yêu cầu tạo phòng."""

        if not self.net.is_connected:
            self.status_lbl.config(
                text="Connect to server first.",
                fg=THEME["error"],
            )
            return

        nickname = self.app.state["username"]

        try:
            self.net.send_message(
                MSG_CREATE_ROOM,
                {"nickname": nickname},
            )

            self.status_lbl.config(
                text="Create room request sent.",
                fg=THEME["text_muted"],
            )

        except (NetworkClientError, OSError) as exc:
            self.status_lbl.config(
                text=f"Cannot create room: {exc}",
                fg=THEME["error"],
            )

    # JOIN ROOM
    def join_room(self):
        """Gửi yêu cầu tham gia phòng."""

        code = self.code_entry.get().strip()

        if not self.net.is_connected:
            self.status_lbl.config(
                text="Connect to server first.",
                fg=THEME["error"],
            )
            return

        if not code:
            self.status_lbl.config(
                text="Enter a room code.",
                fg=THEME["error"],
            )
            return

        nickname = self.app.state["username"]

        try:
            self.net.send_message(
                MSG_JOIN_ROOM,
                {
                    "room_code": code,
                    "nickname": nickname,
                },
            )

            self.status_lbl.config(
                text="Join room request sent.",
                fg=THEME["text_muted"],
            )

        except (NetworkClientError, OSError) as exc:
            self.status_lbl.config(
                text=f"Cannot join room: {exc}",
                fg=THEME["error"],
            )

    # REFRESH ROOM INFORMATION
    def _refresh_room_box(self):
        """Cập nhật thông tin phòng lên giao diện."""

        st = self.app.state
        code = st["room_code"]

        if not code:
            self.room_info.config(text="Not in a room")
            return

        players = st["players"]

        lines = [
            f"Room: {code}",
            f"Status: {st['room_status']}",
        ]

        for i, player in enumerate(players, start=1):
            lines.append(f"Player {i}: {player}")

        self.room_info.config(text="\n".join(lines))

    # HANDLE SERVER MESSAGE
    def on_net_message(self, msg: dict):
        """Phân loại message nhận được từ Server."""

        # NetworkClient xác nhận message có cấu trúc: {"action": "...", "payload": {...}}
        action = msg.get("action")
        payload = msg.get("payload", {})

        if not isinstance(payload, dict):
            return

        if action == MSG_ROOM_CREATED:
            # README: ROOM_CREATED có room_code và status.
            self.app.state["room_code"] = payload.get(
                "room_code", ""
            )
            self.app.state["room_status"] = payload.get(
                "status", ""
            )

            if self.app.state["room_code"]:
                self.code_entry.delete(0, tk.END)
                self.code_entry.insert(
                    0,
                    self.app.state["room_code"],
                )

            self._refresh_room_box()

            self.status_lbl.config(
                text="Room created.",
                fg=THEME["success"],
            )

        elif action == MSG_LOBBY_UPDATE:
            # README: LOBBY_UPDATE có players và status.
            self.app.state["players"] = payload.get(
                "players", []
            )
            self.app.state["room_status"] = payload.get(
                "status", ""
            )

            self._refresh_room_box()

        elif action == MSG_GAME_START:
            # README xác nhận GAME_START có: board, duration_seconds, players.
            # Chưa tự chuyển màn hình vì cần đối chiếu cấu trúc GameFrame và app_window.py.
            pass

        elif action == MSG_ERROR:
            # README: ERROR có code và message.
            error_message = payload.get(
                "message",
                "Unknown server error.",
            )

            self.status_lbl.config(
                text=error_message,
                fg=THEME["error"],
            )

    # CLEAN UP NETWORK
    def close_connection(self):
        """Đóng kết nối khi thoát Lobby hoặc ứng dụng."""

        self.net.disconnect()
