import tkinter as tk
from tkinter import messagebox
from game_logic import SolitaireGame

class SolitaireGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Peg Solitaire - Sprint 2")
        self.root.geometry("520x380")

        self.game = SolitaireGame("English", 7)
        self.selected = None

        # Left Controls Panel
        menu = tk.Frame(self.root, padx=10, pady=10)
        menu.pack(side=tk.LEFT, fill=tk.Y, anchor="nw")

        tk.Label(menu, text="Board Type", font=("Arial", 10, "bold")).pack(anchor="w")
        self.type_var = tk.StringVar(value="English")
        tk.Radiobutton(menu, text="English", variable=self.type_var, value="English").pack(anchor="w")
        tk.Radiobutton(menu, text="Hexagon", variable=self.type_var, value="Hexagon").pack(anchor="w")
        tk.Radiobutton(menu, text="Diamond", variable=self.type_var, value="Diamond").pack(anchor="w")

        tk.Label(menu, text="Board Size", font=("Arial", 10, "bold")).pack(anchor="w", pady=(10, 0))
        self.size_var = tk.StringVar(value="7")
        tk.Entry(menu, textvariable=self.size_var, width=5).pack(anchor="w")

        tk.Button(menu, text="New Game", command=self.reset_game).pack(pady=15)

        # Right Board Canvas
        self.canvas = tk.Canvas(self.root, width=340, height=340, bg="white", highlightbackground="black", highlightthickness=1)
        self.canvas.pack(side=tk.RIGHT, padx=15, pady=15)
        self.canvas.bind("<Button-1>", self.click_board)

        # Trigger initial board render
        self.root.after(10, self.draw_board)

    def reset_game(self):
        b_type = self.type_var.get()
        size = int(self.size_var.get()) if self.size_var.get().isdigit() else 7
        self.game.start_new_game(b_type, size)
        self.selected = None
        self.draw_board()

    def draw_board(self):
        self.canvas.delete("all")

        rows = len(self.game.board)
        cols = len(self.game.board[0])
        cell_size = 42
        offset = 20

        for r in range(rows):
            for c in range(cols):
                val = self.game.board[r][c]
                if val == -1:
                    continue  # Skip invalid off-board squares

                x1 = offset + c * cell_size
                y1 = offset + r * cell_size
                x2 = x1 + cell_size - 4
                y2 = y1 + cell_size - 4

                # Grid slot outline
                self.canvas.create_rectangle(x1, y1, x2, y2, outline="lightgray")

                # Peg states: Yellow = Selected, Blue = Peg (1), Gray = Empty Slot (0)
                if self.selected == (r, c):
                    self.canvas.create_oval(x1, y1, x2, y2, fill="yellow", outline="orange", width=2)
                elif val == 1:
                    self.canvas.create_oval(x1, y1, x2, y2, fill="blue")
                elif val == 0:
                    self.canvas.create_oval(x1 + 8, y1 + 8, x2 - 8, y2 - 8, fill="lightgray")

    def click_board(self, event):
        cell_size = 42
        offset = 20

        c = int((event.x - offset) // cell_size)
        r = int((event.y - offset) // cell_size)

        rows = len(self.game.board)
        cols = len(self.game.board[0])

        if not (0 <= r < rows and 0 <= c < cols) or self.game.board[r][c] == -1:
            return

        if self.selected is None:
            if self.game.board[r][c] == 1:
                self.selected = (r, c)
        else:
            r1, c1 = self.selected
            if (r, c) == (r1, c1):
                self.selected = None
            else:
                success = self.game.make_move(r1, c1, r, c)
                if success:
                    self.selected = None
                    if self.game.check_game_over():
                        msg = "You Won!" if self.game.won else f"Game Over! Remaining pegs: {self.game.get_remaining_pegs()}"
                        messagebox.showinfo("Game Over", msg)
                else:
                    self.selected = None

        self.draw_board()


if __name__ == "__main__":
    root = tk.Tk()
    app = SolitaireGUI(root)
    root.mainloop()


    