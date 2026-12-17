import random
import tkinter as tk


DIFFICULTY_REMOVALS = {
    "Easy": 36,
    "Medium": 46,
    "Hard": 54,
}


class LobbyFrame(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg="#F8FAFC")
        self.app = app
        self.selected_difficulty = tk.StringVar(value=self.app.state["difficulty"])

        top_bar = tk.Frame(self, bg="#F8FAFC")
        top_bar.pack(fill="x", padx=20, pady=16)

        tk.Button(
            top_bar,
            text="← Home",
            font=("Helvetica", 11),
            bg="#E2E8F0",
            fg="#0F172A",
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
            command=lambda: self.app.show_frame("home"),
        ).pack(side="left")

        center = tk.Frame(self, bg="#F8FAFC")
        center.place(relx=0.5, rely=0.48, anchor="center")

        tk.Label(
            center,
            text="Select Difficulty",
            font=("Helvetica", 24, "bold"),
            bg="#F8FAFC",
            fg="#0F172A",
        ).pack(pady=(0, 24))

        for level in ("Easy", "Medium", "Hard"):
            rb = tk.Radiobutton(
                center,
                text=f"{level}  ({DIFFICULTY_REMOVALS[level]} empty cells)",
                variable=self.selected_difficulty,
                value=level,
                font=("Helvetica", 13),
                bg="#F8FAFC",
                fg="#1E293B",
                activebackground="#F8FAFC",
                selectcolor="#DBEAFE",
                cursor="hand2",
            )
            rb.pack(anchor="w", pady=6)

        tk.Button(
            center,
            text="Start Game",
            font=("Helvetica", 14, "bold"),
            bg="#16A34A",
            fg="#FFFFFF",
            activebackground="#15803D",
            activeforeground="#FFFFFF",
            relief="flat",
            padx=28,
            pady=12,
            cursor="hand2",
            command=self.start_game,
        ).pack(pady=(28, 0))

    def on_show(self):
        self.selected_difficulty.set(self.app.state["difficulty"])

    def start_game(self):
        level = self.selected_difficulty.get()
        solution = self._generate_full_board()
        puzzle = self._make_puzzle(solution, DIFFICULTY_REMOVALS[level])

        self.app.state["difficulty"] = level
        self.app.state["solution"] = solution
        self.app.state["puzzle"] = puzzle
        self.app.state["board"] = [row[:] for row in puzzle]
        self.app.state["elapsed_seconds"] = 0
        self.app.state["completed"] = False
        self.app.state["mistakes"] = 0

        self.app.show_frame("game")

    def _generate_full_board(self):
        board = [[0 for _ in range(9)] for _ in range(9)]
        self._fill_cell(board, 0, 0)
        return board

    def _fill_cell(self, board, row, col):
        if row == 9:
            return True
        next_row, next_col = (row, col + 1) if col < 8 else (row + 1, 0)
        nums = list(range(1, 10))
        random.shuffle(nums)
        for num in nums:
            if self._is_valid(board, row, col, num):
                board[row][col] = num
                if self._fill_cell(board, next_row, next_col):
                    return True
                board[row][col] = 0
        return False

    def _is_valid(self, board, row, col, num):
        if num in board[row]:
            return False
        if any(board[r][col] == num for r in range(9)):
            return False
        box_r, box_c = (row // 3) * 3, (col // 3) * 3
        for r in range(box_r, box_r + 3):
            for c in range(box_c, box_c + 3):
                if board[r][c] == num:
                    return False
        return True

    def _make_puzzle(self, solution, removals):
        puzzle = [row[:] for row in solution]
        positions = [(r, c) for r in range(9) for c in range(9)]
        random.shuffle(positions)
        for r, c in positions[:removals]:
            puzzle[r][c] = 0
        return puzzle
    