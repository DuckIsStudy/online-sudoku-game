import tkinter as tk


class HomeFrame(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg="#F8FAFC")
        self.app = app

        center = tk.Frame(self, bg="#F8FAFC")
        center.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            center,
            text="SUDOKU",
            font=("Helvetica", 38, "bold"),
            bg="#B80CA4",
            fg="#0F172A",
        ).pack(pady=(0, 8))

        tk.Label(
            center,
            text="Classic 9x9 Logic Puzzle",
            font=("Helvetica", 13),
            bg="#94215B",
            fg="#000000",
        ).pack(pady=(0, 32))

        tk.Button(
            center,
            text="Enter Lobby",
            font=("Helvetica", 14, "bold"),
            bg="#2563EB",
            fg="#FFFFFF",
            activebackground="#1D4ED8",
            activeforeground="#FFFFFF",
            relief="flat",
            padx=28,
            pady=12,
            cursor="hand2",
            command=lambda: self.app.show_frame("lobby"),
        ).pack()
        