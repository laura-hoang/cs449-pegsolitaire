import tkinter as tk
from tkinter import messagebox, filedialog

from game_logic import create_game, BOARD_TYPES, GAME_MODES
from recording import GameRecorder, GameReplayer, RECORDINGS_DIR

# pause between computer moves
AUTO_DELAY_MS = 500
# moves between automatic randomizations (when enabled)
RANDOMIZE_EVERY = 3

# pixels per board hole
CELL = 46
PAD = 6


class SolitaireGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Peg Solitaire")

        self.game = create_game("Manual", 7, "English")
        self.selected = None
        self.centers = {}      # board position -> (x, y) pixel center on the canvas
        self.auto_job = None   # pending root.after() id while autoplaying
        self.recorder = None   # GameRecorder while "Record game" is checked
        self.replayer = None   # GameReplayer while a replay is running
        self.replay_job = None

        self._build_controls()
        self.status = tk.Label(root, text="")
        self.status.grid(row=1, column=0, pady=(0, 6))
        # the board is drawn as circles on one canvas (redraws cleanly on every Tk version)
        self.canvas = tk.Canvas(root, bg="white", highlightthickness=0)
        self.canvas.grid(row=2, column=0, padx=10, pady=10)
        self.canvas.bind("<Button-1>", self.on_canvas_click)

        self.new_game()

    # ---------- layout ----------
    def _build_controls(self):
        top = tk.Frame(self.root, padx=10, pady=10)
        top.grid(row=0, column=0, sticky="ew")

        tk.Label(top, text="Board size:").grid(row=0, column=0, sticky="w")
        self.size_var = tk.StringVar(value="7")
        tk.OptionMenu(top, self.size_var, "5", "7", "9",
                      command=lambda _: self.new_game()).grid(row=0, column=1, padx=(4, 12))

        tk.Label(top, text="Board type:").grid(row=0, column=2, sticky="w")
        self.type_var = tk.StringVar(value="English")
        tk.OptionMenu(top, self.type_var, *BOARD_TYPES,
                      command=lambda _: self.new_game()).grid(row=0, column=3, padx=(4, 12))

        tk.Label(top, text="Game mode:").grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.mode_var = tk.StringVar(value="Manual")
        for i, mode in enumerate(GAME_MODES):
            tk.Radiobutton(top, text=mode, value=mode, variable=self.mode_var,
                           command=self.new_game).grid(row=1, column=1 + i, sticky="w", pady=(6, 0))

        self.auto_random_var = tk.BooleanVar(value=False)
        tk.Checkbutton(top, text=f"Randomize every {RANDOMIZE_EVERY} moves",
                        variable=self.auto_random_var,
                        command=self.toggle_auto_randomize).grid(row=1, column=3, columnspan=2, sticky="w", pady=(6, 0))

        buttons = tk.Frame(top)
        buttons.grid(row=2, column=0, columnspan=5, pady=(8, 0), sticky="w")
        tk.Button(buttons, text="New Game", command=self.new_game).pack(side="left")
        self.randomize_btn = tk.Button(buttons, text="Randomize", command=self.randomize)
        self.randomize_btn.pack(side="left", padx=6)
        self.autoplay_btn = tk.Button(buttons, text="Autoplay", command=self.toggle_autoplay)
        self.autoplay_btn.pack(side="left")
        self.step_btn = tk.Button(buttons, text="Step", command=self.auto_step)
        self.step_btn.pack(side="left", padx=6)

        # sprint 4: record / replay
        self.record_var = tk.BooleanVar(value=False)
        tk.Checkbutton(buttons, text="Record game", variable=self.record_var,
                       command=self.new_game).pack(side="left", padx=(12, 0))
        tk.Button(buttons, text="Replay...", command=self.choose_replay).pack(side="left", padx=6)

    # ---------- game control ----------
    def new_game(self):
        self.stop_autoplay()
        self.stop_replay()
        mode = self.mode_var.get()
        options = {}
        if mode == "Manual" and self.auto_random_var.get():
            options["randomize_every"] = RANDOMIZE_EVERY
        try:
            self.game = create_game(mode, int(self.size_var.get()),
                                    self.type_var.get(), **options)
        except ValueError as error:
            messagebox.showerror("Invalid settings", str(error))
            return
        self.recorder = GameRecorder(self.game) if self.record_var.get() else None
        self.selected = None
        self.status.config(fg="black")
        self._update_mode_buttons()
        self.draw_board()
        if mode == "Manual":
            self.set_status("New game. Click a green-ringed peg, then a green hole to jump into.")
        else:
            self.set_status("Automated game. Press Autoplay or Step.")
        if self.recorder:
            self.set_status(f"Recording to {self.recorder.path}")

    def _update_mode_buttons(self):
        manual = self.game.mode == "Manual"
        auto = self.game.mode == "Automated"
        on, off = "normal", "disabled"
        self.randomize_btn.config(state=on if manual else off)
        self.autoplay_btn.config(state=on if auto else off)
        self.step_btn.config(state=on if auto else off)

    def randomize(self):
        if self.game.mode != "Manual" or self.game.is_game_over():
            return
        self.game.randomize_board()
        self.selected = None
        self.draw_board()
        self.set_status("Board randomized.")
        self._check_game_over()

    # ---------- manual play ----------
    def toggle_auto_randomize(self):
        """Turn periodic randomization on/off without restarting the game."""
        if self.game.mode == "Manual":
            self.game.randomize_every = RANDOMIZE_EVERY if self.auto_random_var.get() else 0
            state = "on" if self.game.randomize_every else "off"
            self.set_status(f"Randomize every {RANDOMIZE_EVERY} moves is {state}.")

    def click_hole(self, position):
        if self.game.mode == "Replay":
            self.set_status("A replay is running. Press New Game to play.")
            return
        if self.game.mode != "Manual":
            self.set_status("This is an automated game. Use Autoplay or Step.")
            return
        if self.game.is_game_over():
            self.set_status("Game over. Press New Game to play again.")
            return
        if position in self.game.pegs:
            # select a peg, or click it again to deselect
            self.selected = None if position == self.selected else position
            self.draw_board()
            if self.selected:
                if any(st == self.selected for st, _ in self.game.get_legal_moves()):
                    self.set_status("Peg selected (orange). Click a green hole to jump.")
                else:
                    self.set_status("That peg has no legal jumps. Pick another peg.")
            return
        if self.selected is None:
            self.set_status("Select a peg first.")
            return
        if self.game.make_move(self.selected, position):
            self.selected = None
            self.draw_board()
            self.set_status("Nice jump. Pick your next peg.")
            self._check_game_over()
        else:
            self.set_status("That is not a legal move. Try again.")

    # ---------- automated play ----------
    def auto_step(self):
        if self.game.mode != "Automated":
            return False
        move = self.game.make_automated_move()
        self.draw_board()
        if move:
            self.set_status(f"Computer moved {move[0]} -> {move[1]}.")
        if move is None or self._check_game_over():
            self.stop_autoplay()
            return False
        return True

    def toggle_autoplay(self):
        if self.auto_job:
            self.stop_autoplay()
        else:
            self.autoplay_btn.config(text="Pause")
            self._auto_tick()

    def _auto_tick(self):
        if self.auto_step():
            self.auto_job = self.root.after(AUTO_DELAY_MS, self._auto_tick)

    def stop_autoplay(self):
        if self.auto_job:
            self.root.after_cancel(self.auto_job)
            self.auto_job = None
        self.autoplay_btn.config(text="Autoplay")

    # ---------- replay ----------
    def choose_replay(self):
        path = filedialog.askopenfilename(
            title="Choose a recorded game", initialdir=RECORDINGS_DIR,
            filetypes=[("Recorded games", "*.txt"), ("All files", "*.*")])
        if path:
            self.start_replay(path)

    def start_replay(self, path):
        self.stop_autoplay()
        self.stop_replay()
        try:
            replayer = GameReplayer(path)
        except (OSError, ValueError) as error:
            messagebox.showerror("Can't replay", str(error))
            return
        self.replayer = replayer
        self.recorder = None
        self.game = replayer.game
        self.selected = None
        self.status.config(fg="black")
        self._update_mode_buttons()
        self.draw_board()
        self.set_status(f"Replaying {replayer.mode} game ({len(replayer.events)} steps)...")
        self.replay_job = self.root.after(AUTO_DELAY_MS, self._replay_tick)

    def _replay_tick(self):
        self.replay_job = None
        try:
            event = self.replayer.step()
        except ValueError as error:
            messagebox.showerror("Can't replay", str(error))
            return
        self.draw_board()
        if event:
            kind, data = event
            step = f"{self.replayer.index}/{len(self.replayer.events)}"
            if kind == "MOVE":
                self.set_status(f"Replay {step}: move {data[0]} -> {data[1]}")
            else:
                self.set_status(f"Replay {step}: board randomized")
            self.replay_job = self.root.after(AUTO_DELAY_MS, self._replay_tick)
        else:
            self.set_status("Replay finished.")
            self._check_game_over()

    def stop_replay(self):
        if self.replay_job:
            self.root.after_cancel(self.replay_job)
            self.replay_job = None
        self.replayer = None

    # ---------- shared ----------
    def _check_game_over(self):
        if not self.game.is_game_over():
            return False
        if self.recorder:
            self.recorder.record_result(self.game)
        title = self.game.result_title()
        self.set_status(f"{title.upper()}: {self.game.result_message()}")
        self.status.config(fg="green" if self.game.is_win() else "red")
        self.root.update_idletasks()   # show the status before the popup opens
        messagebox.showinfo(title, self.game.result_message())
        return True

    def set_status(self, message):
        mode = self.game.mode
        if mode == "Replay":
            mode = f"Replay of {self.game.recorded_mode}"
        self.status.config(text=f"{message}   |   {mode} · "
                                f"{self.game.board_type} {self.game.size} · "
                                f"Pegs: {self.game.peg_count()}")

    def _pixel_center(self, position):
        # map board position to the (x, y) pixel center of its circle
        a, b = position
        if self.game.board_type == "Hexagon":
            # axial (q, r) -> staggered rows, so the board looks like a hexagon
            radius = self.game.size // 2
            x = (2 * a + b + 2 * radius) * CELL / 2
            y = (b + radius) * CELL * 0.87
        else:
            x, y = b * CELL, a * CELL
        return x + CELL / 2 + PAD, y + CELL / 2 + PAD

    def draw_board(self):
        self.canvas.delete("all")
        self.centers = {pos: self._pixel_center(pos) for pos in self.game.valid_positions}
        width = max(x for x, _ in self.centers.values()) + CELL / 2 + PAD
        height = max(y for _, y in self.centers.values()) + CELL / 2 + PAD
        self.canvas.config(width=width, height=height)

        # targets = holes the selected peg can legally jump into
        legal = self.game.get_legal_moves()
        targets = {e for (st, e) in legal if st == self.selected}
        # in a manual game with nothing selected, outline the pegs that can move
        movable = ({st for st, _ in legal}
                   if self.game.mode == "Manual" and self.selected is None else set())
        last = self.game.last_move
        if last:
            (sr, sc), (er, ec) = last
            jumped = ((sr + er) // 2, (sc + ec) // 2)
        r = CELL * 0.38
        for position, (x, y) in self.centers.items():
            box = (x - r, y - r, x + r, y + r)
            if position == self.selected:
                # selected peg: bright orange with a thick ring
                self.canvas.create_oval(*box, fill="#f97316", outline="#9a3412", width=4)
            elif position in movable:
                # a peg that has a legal jump: green ring
                self.canvas.create_oval(*box, fill="#1f2937", outline="#22c55e", width=4)
            elif position in self.game.pegs:
                self.canvas.create_oval(*box, fill="#1f2937", outline="#1f2937", width=2)
            elif position in targets:
                # legal landing spot for the selected peg: green
                self.canvas.create_oval(*box, fill="#bbf7d0", outline="#16a34a", width=4)
            else:
                self.canvas.create_oval(*box, fill="white", outline="#9ca3af", width=2)

            if last and position == last[1]:
                # where the last move landed: blue ring around the peg
                self.canvas.create_oval(x - r - 4, y - r - 4, x + r + 4, y + r + 4,
                                        outline="#2563eb", width=4)
            elif last and position == last[0] and position not in targets:
                # where the jumping peg came from: dashed blue ring
                self.canvas.create_oval(*box, outline="#2563eb", width=3, dash=(4, 3))
            elif last and position == jumped and position not in targets:
                # the peg that was jumped and removed: red X
                d = r * 0.5
                self.canvas.create_line(x - d, y - d, x + d, y + d, fill="#dc2626", width=4)
                self.canvas.create_line(x - d, y + d, x + d, y - d, fill="#dc2626", width=4)

    def on_canvas_click(self, event):
        # find the circle under the mouse and treat it as a click on that hole
        for position, (x, y) in self.centers.items():
            if (event.x - x) ** 2 + (event.y - y) ** 2 <= (CELL / 2) ** 2:
                self.click_hole(position)
                return

if __name__ == "__main__":
    root = tk.Tk()
    SolitaireGUI(root)
    root.mainloop()





