import os
from datetime import datetime

from game_logic import SolitaireGame, BOARD_TYPES, GAME_MODES

RECORDINGS_DIR = "recordings"


class GameRecorder:
    # writes each event of one game to text file as it happens

    def __init__(self, game, path=None):
        if path is None:
            os.makedirs(RECORDINGS_DIR, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            path = os.path.join(RECORDINGS_DIR, f"game_{stamp}.txt")
            n = 2
            while os.path.exists(path):   # two games in the same second
                path = os.path.join(RECORDINGS_DIR, f"game_{stamp}_{n}.txt")
                n += 1
        self.path = path
        self.finished = False
        with open(self.path, "w") as f:
            f.write("# Peg Solitaire recording\n")
            f.write(f"MODE {game.mode}\n")
            f.write(f"BOARD {game.board_type}\n")
            f.write(f"SIZE {game.size}\n")
        game.recorder = self

    def _write(self, line):
        # append right away so the file is never lost if the app closes
        with open(self.path, "a") as f:
            f.write(line + "\n")

    def record_move(self, start, end):
        self._write(f"MOVE {start[0]} {start[1]} {end[0]} {end[1]}")

    def record_randomize(self, pegs):
        cells = " ".join(f"{a},{b}" for a, b in sorted(pegs))
        self._write(f"RANDOMIZE {cells}")

    def record_result(self, game):
        if self.finished:
            return
        self.finished = True
        outcome = "WIN" if game.is_win() else "LOSE"
        self._write(f"RESULT {outcome} {game.peg_count()}")


class ReplayGame(SolitaireGame):
    # a board that only changes by applying recorded events

    mode = "Replay"

    def __init__(self, size, board_type, recorded_mode):
        self.recorded_mode = recorded_mode
        super().__init__(size, board_type)


class GameReplayer:
    # loads a recording file and steps through it one event at a time

    def __init__(self, path):
        self.path = path
        self.mode = None
        self.board_type = None
        self.size = None
        self.events = []
        self.result = None
        self._parse()
        self.game = ReplayGame(self.size, self.board_type, self.mode)
        self.index = 0

    def _parse(self):
        with open(self.path) as f:
            for number, raw in enumerate(f, start=1):
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                key, _, rest = line.partition(" ")
                try:
                    self._parse_line(key, rest.split())
                except (ValueError, IndexError):
                    raise ValueError(f"Bad line {number} in recording: {line}")
        if self.mode not in GAME_MODES or self.board_type not in BOARD_TYPES or self.size is None:
            raise ValueError("Recording is missing MODE, BOARD or SIZE")

    def _parse_line(self, key, parts):
        if key == "MODE":
            self.mode = parts[0]
        elif key == "BOARD":
            self.board_type = parts[0]
        elif key == "SIZE":
            self.size = int(parts[0])
        elif key == "MOVE":
            a, b, c, d = (int(p) for p in parts)
            self.events.append(("MOVE", ((a, b), (c, d))))
        elif key == "RANDOMIZE":
            pegs = set()
            for cell in parts:
                x, y = cell.split(",")
                pegs.add((int(x), int(y)))
            self.events.append(("RANDOMIZE", pegs))
        elif key == "RESULT":
            self.result = (parts[0], int(parts[1]))
        else:
            raise ValueError(f"Unknown key {key}")

    def has_next(self):
        return self.index < len(self.events)

    def step(self):
        # apply the next event returns the event, or none when finished
        if not self.has_next():
            return None
        kind, data = self.events[self.index]
        if kind == "MOVE":
            if not self.game.make_move(*data):
                raise ValueError(f"Recorded move {data} is not legal on this board")
        else:
            if not data <= self.game.valid_positions:
                raise ValueError("Recorded randomize has pegs off the board")
            self.game.pegs = set(data)
            self.game.last_move = None
        self.index += 1
        return kind, data

    def play_all(self):
        while self.step():
            pass
        return self.game