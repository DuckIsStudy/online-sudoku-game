import tkinter as tk
from Shared.constants import THEME


class HomeFrame(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=THEME["bg_main"])
        self.app = app

        center = tk.Frame(self, bg=THEME["bg_main"])
        center.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            center,
            text="SUDOKU",
            font=("Helvetica", 38, "bold"),
            bg=THEME["bg_main"],
            fg=THEME["text_tile"],
        ).pack(pady=(0, 8))

        tk.Label(
            center,
            text="Online Multiplayer Logic Puzzple",
            font=("Helvetica", 13),
            bg=THEME["bg_main"],
            fg=THEME{"text_muted"},
        ).pack(pady=(0, 32))

        tk.Button(
            center,
            text="Enter Lobby",
            font=("Helvetica", 14, "bold"),
            bg=THEME["btn_primary"],
            fg="#FFFFFF",
            activebackground=THEME["btn_primary_hover"],
            activeforeground="#FFFFFF",
            relief="flat",
            padx=32,
            pady=12,
            cursor="hand2",
            command=lambda: self.app.show_frame("lobby"),
        ).pack()
        