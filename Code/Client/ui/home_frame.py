import tkinter as tk


class HomeFrame(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg="#FFF5F7")
        self.app = app

        center = tk.Frame(self, bg="#FFF5F7")
        center.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            center,
            text="SUDOKU",
            font=("Helvetica", 38, "bold"),
            bg="#FFF5F7",
            fg="#831843",
        ).pack(pady=(0, 8))

        tk.Label(
            center,
            text="Online Multiplayer Logic Puzzple",
            font=("Helvetica", 13),
            bg="#FFF5F7",
            fg="#9D174D",
        ).pack(pady=(0, 32))

        tk.Button(
            center,
            text="Enter Lobby",
            font=("Helvetica", 14, "bold"),
            bg="#EC4899",
            fg="#FFFFFF",
            activebackground="#DB2777",
            activeforeground="#FFFFFF",
            relief="flat",
            padx=32,
            pady=12,
            cursor="hand2",
            command=lambda: self.app.show_frame("lobby"),
        ).pack()
        