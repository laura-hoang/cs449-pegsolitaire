import random


BOARD_TYPES = ("English", "Hexagon", "Diamond")
GAME_MODES = ("Manual", "Automated")

# jump vectors (two holes away). square boards use 4 straight directions.
SQUARE_JUMPS = ((2, 0), (-2, 0), (0, 2), (0, -2))
# hexagon boards use axial coordinates (q, r)
HEX_JUMPS = SQUARE_JUMPS + ((2, -2), (-2, 2))


class SolitaireGame:
    mode = "Base"

    def __init__(self, size=7, board_type="English", seed=None):
        self.rng = random.Random(seed)
        self.recorder = None   # set by GameRecorder when recording is on
        self.start_new_game(size, board_type)

    # setup
    def start_new_game(self, size=7, board_type="English"):
        if not isinstance(size, int) or size < 3 or size % 2 == 0:
            raise ValueError("Board size must be an odd number of at least 3")
        if board_type not in BOARD_TYPES:
            raise ValueError(f"Unknown board type: {board_type}")

        self.size = size
        self.board_type = board_type
        self.valid_positions = self._make_positions()
        self.move_count = 0
        self.last_move = None

        # every hole starts filled except the center
        self.pegs = set(self.valid_positions)
        self.pegs.discard(self.center())

    def center(self):
        if self.board_type == "Hexagon":
            return (0, 0)
        return (self.size // 2, self.size // 2)

    def _make_positions(self):
        n = self.size
        positions = set()
        if self.board_type == "English":
            arm = max(1, n // 3)
            for r in range(n):
                for c in range(n):
                    if arm <= r < n - arm or arm <= c < n - arm:
                        positions.add((r, c))

        elif self.board_type == "Diamond":
            mid = n // 2
            for r in range(n):
                for c in range(n):
                    if abs(r - mid) + abs(c - mid) <= mid:
                        positions.add((r, c))

        else:
            radius = n // 2
            for q in range(-radius, radius + 1):
                for r in range(-radius, radius + 1):
                    if max(abs(q), abs(r), abs(q + r)) <= radius:
                        positions.add((q, r))
        return positions

    # queries
    def jump_directions(self):
        return HEX_JUMPS if self.board_type == "Hexagon" else SQUARE_JUMPS

    def is_valid_position(self, position):
        return position in self.valid_positions

    def is_occupied(self, position):
        return position in self.pegs

    def peg_count(self):
        return len(self.pegs)

    def is_valid_move(self, start, end):
        if start not in self.pegs:
            return False
        if end not in self.valid_positions or end in self.pegs:
            return False
        delta = (end[0] - start[0], end[1] - start[1])
        if delta not in self.jump_directions():
            return False
        middle = (start[0] + delta[0] // 2, start[1] + delta[1] // 2)
        return middle in self.pegs

    def get_legal_moves(self):
        # all (start, end) jumps available
        moves = []
        for start in sorted(self.pegs):
            for dr, dc in self.jump_directions():
                end = (start[0] + dr, start[1] + dc)
                if self.is_valid_move(start, end):
                    moves.append((start, end))
        return moves

    def has_legal_moves(self):
        return bool(self.get_legal_moves())

    def is_game_over(self):
        return not self.has_legal_moves()

    def is_win(self):
        return self.peg_count() == 1

    def result_title(self):
        return "You win!" if self.is_win() else "You lose"

    def result_message(self):
        # win = exactly one peg left when no moves remain otherwise loss
        if self.is_win():
            return "Only one peg left. You solved the board!"
        return (f"No more legal moves with {self.peg_count()} pegs left. "
                f"(To win, finish with only 1 peg.)")

    # actions
    def make_move(self, start, end):
        # jump peg at start over its neighbor into end.
        # returns true if move was made, false if it was illegal
        if not self.is_valid_move(start, end):
            return False
        middle = ((start[0] + end[0]) // 2, (start[1] + end[1]) // 2)
        self.pegs.remove(start)
        self.pegs.remove(middle)
        self.pegs.add(end)
        self.move_count += 1
        self.last_move = (start, end)
        if self.recorder:
            self.recorder.record_move(start, end)
        return True

    def randomize_board(self, attempts=200):
        # scatter current pegs over random holes.
        count = self.peg_count()
        holes = sorted(self.valid_positions)
        for _ in range(attempts):
            self.pegs = set(self.rng.sample(holes, count))
            if self.has_legal_moves():
                break
        self.last_move = None
        if self.recorder:
            self.recorder.record_randomize(self.pegs)
        return self.pegs


class ManualGame(SolitaireGame):
    # human player chooses each move

    mode = "Manual"

    def __init__(self, size=7, board_type="English", seed=None, randomize_every=0):
        self.randomize_every = randomize_every
        super().__init__(size, board_type, seed)

    def make_move(self, start, end):
        moved = super().make_move(start, end)
        if (moved and self.randomize_every > 0
                and self.move_count % self.randomize_every == 0
                and not self.is_game_over()):
            self.randomize_board()
        return moved


class AutomatedGame(SolitaireGame):
    # computer chooses each move at random from legal moves

    mode = "Automated"

    def make_automated_move(self):
        # make one computer move
        moves = self.get_legal_moves()
        if not moves:
            return None
        start, end = self.rng.choice(moves)
        self.make_move(start, end)
        return (start, end)

    def play_until_over(self, max_moves=1000):
        # keep making computer moves until no legal moves remain
        made = 0
        while made < max_moves and self.make_automated_move():
            made += 1
        return made


def create_game(mode="Manual", size=7, board_type="English", seed=None, **options):
    # factory: build game subclass that matches chosen mode
    if mode == "Manual":
        return ManualGame(size, board_type, seed, **options)
    if mode == "Automated":
        return AutomatedGame(size, board_type, seed)
    raise ValueError(f"Unknown game mode: {mode}")


