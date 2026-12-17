import json
import tkinter as tk

STATS_FILE = "players.json"


class ResultFrame(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg="#F8FAFC")
        self.app = app

        center = tk.Frame(self, bg="#F8FAFC")
        center.place(relx=0.5, rely=0.48, anchor="center")

        self.title_label = tk.Label(
            center,
            text="",
            font=("Helvetica", 28, "bold"),
            bg="#F8FAFC",
            fg="#0F172A",
        )
        self.title_label.pack(pady=(0, 18))

        self.stats_label = tk.Label(
            center,
            text="",
            font=("Helvetica", 13),
            bg="#F8FAFC",
            fg="#334155",
            justify="center",
        )
        self.stats_label.pack(pady=(0, 28))

        btn_row = tk.Frame(center, bg="#F8FAFC")
        btn_row.pack()

        tk.Button(
            btn_row,
            text="Play Again",
            font=("Helvetica", 12, "bold"),
            bg="#16A34A",
            fg="#FFFFFF",
            relief="flat",
            padx=20,
            pady=10,
            cursor="hand2",
            command=lambda: self.app.show_frame("lobby"),
        ).pack(side="left", padx=6)

        tk.Button(
            btn_row,
            text="Home",
            font=("Helvetica", 12, "bold"),
            bg="#E2E8F0",
            fg="#0F172A",
            relief="flat",
            padx=20,
            pady=10,
            cursor="hand2",
            command=lambda: self.app.show_frame("home"),
        ).pack(side="left", padx=6)

    def on_show(self):
        state = self.app.state
        secs = state["elapsed_seconds"]
        time_str = f"{secs // 60:02d}:{secs % 60:02d}"
        filled = sum(1 for r in range(9) for c in range(9) if state["board"][r][c] != 0)
        player = state["active_player"]

        p_stat = state["player_stats"].setdefault(
            player, {"games": 0, "wins": 0, "best_seconds": None}
        )
        p_stat["games"] = p_stat.get("games", 0) + 1
        if state["completed"]:
            p_stat["wins"] = p_stat.get("wins", 0) + 1
            best = p_stat.get("best_seconds")
            if best is None or secs < best:
                p_stat["best_seconds"] = secs

        try:
            with open(STATS_FILE, "w", encoding="utf-8") as f:
                json.dump(state["player_stats"], f, indent=2)
        except OSError:
            pass

        if state["completed"]:
            self.title_label.config(text="Puzzle Solved!", fg="#16A34A")
        else:
            self.title_label.config(text="Round Finished", fg="#0F172A")

        self.stats_label.config(
            text=(
                f"Player: {player}\n"
                f"Mode: {state['mode']}  |  Difficulty: {state['difficulty']}\n"
                f"Time: {time_str}\n"
                f"Filled Cells: {filled} / 81\n"
                f"Mistakes: {state['mistakes']}"
            )
        )
        