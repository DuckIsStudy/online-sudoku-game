import tkinter as tk


class GameFrame(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg="#F8FAFC")
        self.app = app
        self.selected = (0, 0)
        self.cells = [[None for _ in range(9)] for _ in range(9)]
        self.timer_job = None

        header = tk.Frame(self, bg="#F8FAFC")
        header.pack(fill="x", padx=20, pady=(14, 8))

        self.info_label = tk.Label(
            header,
            text="Player 1 | Easy",
            font=("Helvetica", 12, "bold"),
            bg="#F8FAFC",
            fg="#0F172A",
        )
        self.info_label.pack(side="left")

        self.timer_label = tk.Label(
            header,
            text="00:00",
            font=("Helvetica", 12, "bold"),
            bg="#F8FAFC",
            fg="#2563EB",
        )
        self.timer_label.pack(side="right")

        self.status_label = tk.Label(
            self,
            text="Click a cell and press 1–9 (or use keypad below)",
            font=("Helvetica", 10),
            bg="#F8FAFC",
            fg="#64748B",
        )
        self.status_label.pack(pady=(0, 8))

        grid_wrapper = tk.Frame(self, bg="#1E293B", padx=3, pady=3)
        grid_wrapper.pack()

        for br in range(3):
            for bc in range(3):
                block = tk.Frame(grid_wrapper, bg="#1E293B", padx=2, pady=2)
                block.grid(row=br, column=bc, padx=1, pady=1)
                for ir in range(3):
                    for ic in range(3):
                        r = br * 3 + ir
                        c = bc * 3 + ic
                        cell = tk.Label(
                            block,
                            text="",
                            width=3,
                            height=1,
                            font=("Helvetica", 20, "bold"),
                            bg="#FFFFFF",
                            fg="#0F172A",
                            relief="ridge",
                            bd=1,
                            cursor="hand2",
                        )
                        cell.grid(row=ir, column=ic, padx=1, pady=1, ipadx=4, ipady=4)
                        cell.bind("<Button-1>", lambda e, row=r, col=c: self.select_cell(row, col))
                        self.cells[r][c] = cell

        keypad = tk.Frame(self, bg="#F8FAFC")
        keypad.pack(pady=(14, 8))

        for n in range(1, 10):
            tk.Button(
                keypad,
                text=str(n),
                font=("Helvetica", 12, "bold"),
                width=3,
                bg="#E2E8F0",
                fg="#0F172A",
                relief="flat",
                cursor="hand2",
                command=lambda val=n: self.set_value(val),
            ).pack(side="left", padx=3)

        tk.Button(
            keypad,
            text="Clear",
            font=("Helvetica", 11, "bold"),
            bg="#FEE2E2",
            fg="#991B1B",
            relief="flat",
            padx=8,
            cursor="hand2",
            command=lambda: self.set_value(0),
        ).pack(side="left", padx=(8, 0))

        actions = tk.Frame(self, bg="#F8FAFC")
        actions.pack(pady=(6, 14))

        tk.Button(
            actions,
            text="Solve",
            font=("Helvetica", 11),
            bg="#E2E8F0",
            fg="#0F172A",
            relief="flat",
            padx=14,
            pady=7,
            cursor="hand2",
            command=self.solve_board,
        ).pack(side="left", padx=5)

        tk.Button(
            actions,
            text="Submit",
            font=("Helvetica", 11, "bold"),
            bg="#2563EB",
            fg="#FFFFFF",
            relief="flat",
            padx=16,
            pady=7,
            cursor="hand2",
            command=self.submit_board,
        ).pack(side="left", padx=5)

        tk.Button(
            actions,
            text="Quit",
            font=("Helvetica", 11),
            bg="#CBD5E1",
            fg="#0F172A",
            relief="flat",
            padx=14,
            pady=7,
            cursor="hand2",
            command=self.quit_game,
        ).pack(side="left", padx=5)

        self.bind_all("<Key>", self._on_key)

    def on_show(self):
        self._update_header()
        self.status_label.config(text="Click a cell and press 1–9 (or use keypad below)", fg="#64748B")
        self.select_cell(0, 0)
        self.render_board()
        self._start_timer()

    def _update_header(self):
        player = self.app.state["active_player"]
        diff = self.app.state["difficulty"]
        mode = self.app.state["mode"]
        self.info_label.config(text=f"{player}  |  {diff}  ({mode})")

    def _advance_turn(self):
        players = self.app.state["players"]
        if self.app.state["mode"] == "Turn-Based" and len(players) > 1:
            next_idx = (self.app.state["turn_index"] + 1) % len(players)
            self.app.state["turn_index"] = next_idx
            self.app.state["active_player"] = players[next_idx]
            self._update_header()

    def _start_timer(self):
        self._stop_timer()
        self._update_timer_label()
        self.timer_job = self.after(1000, self._tick)

    def _stop_timer(self):
        if self.timer_job is not None:
            self.after_cancel(self.timer_job)
            self.timer_job = None

    def _tick(self):
        if self.app.frames.get("game") and self.app.frames["game"].winfo_ismapped():
            self.app.state["elapsed_seconds"] += 1
            self._update_timer_label()
            self.timer_job = self.after(1000, self._tick)

    def _update_timer_label(self):
        secs = self.app.state["elapsed_seconds"]
        self.timer_label.config(text=f"{secs // 60:02d}:{secs % 60:02d}")

    def select_cell(self, r, c):
        self.selected = (r, c)
        self.render_board()

    def _on_key(self, event):
        if not self.winfo_ismapped():
            return
        r, c = self.selected
        if event.char in "123456789":
            self.set_value(int(event.char))
        elif event.keysym in ("BackSpace", "Delete", "0"):
            self.set_value(0)
        elif event.keysym == "Up":
            self.select_cell((r - 1) % 9, c)
        elif event.keysym == "Down":
            self.select_cell((r + 1) % 9, c)
        elif event.keysym == "Left":
            self.select_cell(r, (c - 1) % 9)
        elif event.keysym == "Right":
            self.select_cell(r, (c + 1) % 9)

    def set_value(self, val):
        r, c = self.selected
        if self.app.state["puzzle"][r][c] != 0:
            self.status_label.config(text="Fixed puzzle cells cannot be modified", fg="#DC2626")
            return

        self.app.state["board"][r][c] = val
        if val != 0 and val != self.app.state["solution"][r][c]:
            self.app.state["mistakes"] += 1
            self.status_label.config(text="Doesn't match solution", fg="#DC2626")
        else:
            self.status_label.config(text="Updated", fg="#16A34A")

        self.render_board()

        if self.app.state["board"] == self.app.state["solution"]:
            self.app.state["completed"] = True
            self._stop_timer()
            self.app.show_frame("result")
            return

        if val != 0:
            self._advance_turn()

    def solve_board(self):
        for r in range(9):
            for c in range(9):
                if self.app.state["puzzle"][r][c] == 0:
                    self.app.state["board"][r][c] = self.app.state["solution"][r][c]
        self.render_board()
        self.status_label.config(text="Board filled with solution", fg="#2563EB")

    def submit_board(self):
        self._stop_timer()
        self.app.state["completed"] = self.app.state["board"] == self.app.state["solution"]
        self.app.show_frame("result")

    def quit_game(self):
        self._stop_timer()
        self.app.state["completed"] = False
        self.app.show_frame("result")

    def render_board(self):
        board = self.app.state["board"]
        puzzle = self.app.state["puzzle"]
        solution = self.app.state["solution"]
        sel_r, sel_c = self.selected

        for r in range(9):
            for c in range(9):
                val = board[r][c]
                is_fixed = puzzle[r][c] != 0
                is_selected = (r, c) == (sel_r, sel_c)
                same_unit = (r == sel_r or c == sel_c or (r // 3 == sel_r // 3 and c // 3 == sel_c // 3))

                if is_selected:
                    bg = "#BFDBFE"
                elif same_unit:
                    bg = "#EFF6FF"
                elif is_fixed:
                    bg = "#F1F5F9"
                else:
                    bg = "#FFFFFF"

                if is_fixed:
                    fg = "#0F172A"
                elif val != 0 and val != solution[r][c]:
                    fg = "#DC2626"
                else:
                    fg = "#1D4ED8"

                self.cells[r][c].config(
                    text=str(val) if val != 0 else "",
                    bg=bg,
                    fg=fg,
                )
                