class SolitaireGame:
    def __init__(self, board_type="English", size=7):
        self.board_type = board_type
        self.size = size
        self.board = []
        self.game_over = False
        self.won = False
        self.start_new_game(board_type, size)

    def start_new_game(self, board_type, size):
        self.board_type = board_type
        self.size = size
        self.game_over = False
        self.won = False

        if self.board_type == "Diamond":
            self.board = [
                [-1, -1, -1,  1, -1, -1, -1],
                [-1, -1,  1,  1,  1, -1, -1],
                [-1,  1,  1,  1,  1,  1, -1],
                [ 1,  1,  1,  0,  1,  1,  1],
                [-1,  1,  1,  1,  1,  1, -1],
                [-1, -1,  1,  1,  1, -1, -1],
                [-1, -1, -1,  1, -1, -1, -1]
            ]
        else:  # English or Hexagon layout
            self.board = [
                [-1, -1,  1,  1,  1, -1, -1],
                [-1, -1,  1,  1,  1, -1, -1],
                [ 1,  1,  1,  1,  1,  1,  1],
                [ 1,  1,  1,  0,  1,  1,  1],  # Center empty
                [ 1,  1,  1,  1,  1,  1,  1],
                [-1, -1,  1,  1,  1, -1, -1],
                [-1, -1,  1,  1,  1, -1, -1]
            ]

    def is_valid_move(self, start_r, start_c, end_r, end_c):
        if not (0 <= start_r < len(self.board) and 0 <= start_c < len(self.board[0])):
            return False
        if not (0 <= end_r < len(self.board) and 0 <= end_c < len(self.board[0])):
            return False
        if self.board[start_r][start_c] != 1 or self.board[end_r][end_c] != 0:
            return False

        dr, dc = end_r - start_r, end_c - start_c
        if (abs(dr) == 2 and dc == 0) or (abs(dc) == 2 and dr == 0):
            mid_r, mid_c = start_r + dr // 2, start_c + dc // 2
            return self.board[mid_r][mid_c] == 1
        return False

    def make_move(self, start_r, start_c, end_r, end_c):
        if self.is_valid_move(start_r, start_c, end_r, end_c):
            mid_r, mid_c = start_r + (end_r - start_r) // 2, start_c + (end_c - start_c) // 2
            self.board[start_r][start_c] = 0
            self.board[mid_r][mid_c] = 0
            self.board[end_r][end_c] = 1
            self.check_game_over()
            return True
        return False

    def get_remaining_pegs(self):
        return sum(row.count(1) for row in self.board)

    def has_legal_moves(self):
        rows, cols = len(self.board), len(self.board[0])
        directions = [(-2, 0), (2, 0), (0, -2), (0, 2)]
        for r in range(rows):
            for c in range(cols):
                if self.board[r][c] == 1:
                    for dr, dc in directions:
                        if self.is_valid_move(r, c, r + dr, c + dc):
                            return True
        return False

    def check_game_over(self):
        if not self.has_legal_moves():
            self.game_over = True
            self.won = (self.get_remaining_pegs() == 1)
        return self.game_over

    