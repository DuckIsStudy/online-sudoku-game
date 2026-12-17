import tkinter as tk
from home_frame import HomeFrame
from lobby_frame import LobbyFrame
from game_frame import GameFrame
from result_frame import ResultFrame


class AppWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sudoku")
        self.geometry("680x700")
        self.minsize(600, 640)
        self.configure(bg="#F8FAFC")

        self.state = {
            "difficulty": "Easy",
            "mode": "Solo",
            "players": ["Player 1"],
            "active_player": "Player 1",
            "turn_index": 0,
            "player_stats": {
                "Player 1": {"games": 0, "wins": 0, "best_seconds": None}
            },
            "puzzle": [],
            "solution": [],
            "board": [],
            "elapsed_seconds": 0,
            "completed": False,
            "mistakes": 0,
        }

        container = tk.Frame(self, bg="#F8FAFC")
        container.pack(fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self.frames = {}
        frame_classes = {
            "home": HomeFrame,
            "lobby": LobbyFrame,
            "game": GameFrame,
            "result": ResultFrame,
        }

        for name, FrameClass in frame_classes.items():
            frame = FrameClass(parent=container, app=self)
            self.frames[name] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        self.show_frame("home")

    def show_frame(self, name):
        frame = self.frames[name]
        if hasattr(frame, "on_show"):
            frame.on_show()
        frame.tkraise()


if __name__ == "__main__":
    app = AppWindow()
    app.mainloop()
    