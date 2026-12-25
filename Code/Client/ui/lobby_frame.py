import tkinter as tk
import threading
from Shared.constants import (
    MSG_CREATE_ROOM,
    MSG_ERROR,
    MSG_GAME_START,
    MSG_JOIN_ROOM,
    MSG_LOGIN,
    MSG_LOGIN_OK,
    MSG_OPPONENT_LEFT,
    MSG_READY,
    MSG_ROOM_JOINED,
    MSG_ROOM_UPDATE,
    MSG_SET_DIFFICULTY,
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
        self.app.state.setdefault("difficulty", "Easy")
        self.app.state.setdefault("room_code", "")
        self.app.state.setdefault("players", [])
        self.app.state.setdefault("ready", [])

        self.diff_var = tk.StringVar(
            value=self.app.state["difficulty"]
        )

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

        # DIFFICULTY ROW
        diff_row = tk.Frame(box, bg=THEME["bg_main"])
        diff_row.pack(fill="x", pady=(0, 12))

        tk.Label(
            diff_row,
            text="Difficulty:",
            font=("Helvetica", 11, "bold"),
            bg=THEME["bg_main"],
            fg=THEME["text_main"],
        ).pack(side="left", padx=(0, 8))

        for d in ("Easy", "Medium", "Hard"):
            tk.Radiobutton(
                diff_row,
                text=d,
                variable=self.diff_var,
                value=d,
                font=("Helvetica", 11),
                bg=THEME["bg_main"],
                fg=THEME["text_main"],
                activebackground=THEME["bg_main"],
                selectcolor=THEME["bg_unit"],
                command=self.on_diff_change,
            ).pack(side="left", padx=6)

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

        # READY BUTTON
        self.ready_btn = tk.Button(
            box,
            text="Ready",
            font=("Helvetica", 13, "bold"),
            bg=THEME["btn_primary"],
            fg="#FFFFFF",
            activebackground=THEME["btn_primary_hover"],
            relief="flat",
            padx=28,
            pady=10,
            cursor="hand2",
            state="disabled",
            command=self.send_ready,
        )
        self.ready_btn.pack()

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
        """Kết nối TCP Server và chuẩn bị đăng nhập."""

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
            args=(host, port, name),
            daemon=True,
        ).start()

    def _connect_worker(self, host, port, name):
        """Kết nối TCP trong luồng phụ."""

        try:
            self.net.connect(host, port)

            # CẦN BỔ SUNG:
            # Gửi MSG_LOGIN bằng NetworkClient.send_message().
            # Chưa có cấu trúc payload LOGIN.
            # Cần Shared/protocol.py và Server/client_handler.py.
            pass

            self.receive_thread = threading.Thread(
                target=self._receive_loop,
                daemon=True,
            )
            self.receive_thread.start()

            self.after(
                0,
                lambda: self.status_lbl.config(
                    text="TCP connected. Login protocol is pending.",
                    fg=THEME["text_muted"],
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

        # CẦN BỔ SUNG:
        # Gửi MSG_CREATE_ROOM bằng send_message(action, payload).
        # Test NetworkClient chỉ kiểm tra gửi JSON qua TCP,
        # chưa xác nhận payload CREATE_ROOM của game.
        # Cần Shared/protocol.py và Server/client_handler.py.
        pass

    # JOIN ROOM
    def join_room(self):
        """Xử lý yêu cầu tham gia phòng."""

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

        # CẦN BỔ SUNG:
        # Gửi MSG_JOIN_ROOM và mã phòng đến Server.
        # Chưa có cấu trúc payload được xác nhận.
        # Cần Shared/protocol.py và Server/room_manager.py.
        pass

    # CHANGE DIFFICULTY
    def on_diff_change(self):
        """Lưu độ khó được chọn."""

        difficulty = self.diff_var.get()
        self.app.state["difficulty"] = difficulty

        if self.app.state["room_code"] and self.net.is_connected:

            # CẦN BỔ SUNG:
            # Gửi MSG_SET_DIFFICULTY đến Server.
            # Chưa có cấu trúc payload được xác nhận.
            # Cần Shared/protocol.py và Server/room_manager.py.
            pass

    # READY
    def send_ready(self):
        """Xử lý trạng thái Ready."""

        if not self.net.is_connected:
            self.status_lbl.config(
                text="Not connected to server.",
                fg=THEME["error"],
            )
            return

        if not self.app.state["room_code"]:
            return

        # CẦN BỔ SUNG:
        # Gửi MSG_READY đến Server.
        # Chưa có cấu trúc payload được xác nhận.
        # Cần Shared/protocol.py và Server/room_manager.py.
        pass

    # REFRESH ROOM INFORMATION
    def _refresh_room_box(self):
        """Cập nhật thông tin phòng lên giao diện."""

        st = self.app.state
        code = st["room_code"]

        if not code:
            self.room_info.config(text="Not in a room")
            self.ready_btn.config(
                state="disabled",
                text="Ready",
            )
            return

        players = st["players"]
        ready = set(st["ready"])

        lines = [
            f"Room: {code}  |  Difficulty: {st['difficulty']}"
        ]

        for i in range(2):
            if i < len(players):
                player = players[i]

                mark = (
                    " [READY]"
                    if player in ready
                    else " [Not Ready]"
                )

                lines.append(f"Player {i + 1}: {player}{mark}")

            else:
                lines.append(f"Player {i + 1}: (Waiting...)")

        self.room_info.config(text="\n".join(lines))

        can_ready = (
            len(players) == 2
            and st["username"] not in ready
        )

        self.ready_btn.config(
            state="normal" if can_ready else "disabled",
            text="Ready",
        )

    # HANDLE SERVER MESSAGE
    def on_net_message(self, msg: dict):
        """Phân loại message nhận được từ Server."""

        # NetworkClient xác nhận message có cấu trúc:
        # {"action": "...", "payload": {...}}
        action = msg.get("action")
        payload = msg.get("payload", {})

        if not isinstance(payload, dict):
            return

        if action == MSG_LOGIN_OK:

            # CẦN BỔ SUNG:
            # Xác định các trường trong payload phản hồi LOGIN.
            # Cần Shared/protocol.py và Server/client_handler.py.
            pass

        elif action in (
            MSG_ROOM_JOINED,
            MSG_ROOM_UPDATE,
            MSG_OPPONENT_LEFT,
        ):

            # CẦN BỔ SUNG:
            # Xác định payload chứa room_code, difficulty, players và ready như thế nào.
            # Cần Shared/protocol.py và Server/room_manager.py.
            pass

        elif action == MSG_GAME_START:

            # CẦN BỔ SUNG:
            # Đối chiếu cấu trúc puzzle, board, turn, scores và mistakes với Game Frame.
            # Cần Server/sudoku_logic.py, game_frame.py và app_window.py để xác nhận show_frame("game").
            pass

        elif action == MSG_ERROR:

            # CẦN BỔ SUNG:
            # Xác định trường nội dung lỗi trong payload.
            # Cần Shared/protocol.py và Server/client_handler.py.
            pass

    # CLEAN UP NETWORK
    def close_connection(self):
        """Đóng kết nối khi thoát Lobby hoặc ứng dụng."""

        self.net.disconnect()
