import unittest

from game_logic import (SolitaireGame, ManualGame, AutomatedGame, create_game)


class TestBoardSizeAndType(unittest.TestCase):
    # user story 1: choose board size and type
    def test_default_board_is_english_7(self):
        game = create_game()
        self.assertEqual(game.board_type, "English")
        self.assertEqual(game.size, 7)
        self.assertEqual(len(game.valid_positions), 33)

    def test_hexagon_board_has_correct_hole_count(self):
        game = create_game("Manual", 7, "Hexagon")
        self.assertEqual(len(game.valid_positions), 37)

    def test_diamond_board_has_correct_hole_count(self):
        game = create_game("Manual", 5, "Diamond")
        self.assertEqual(len(game.valid_positions), 13)

    def test_invalid_size_rejected(self):
        with self.assertRaises(ValueError):
            create_game("Manual", 6, "English")

    def test_invalid_type_rejected(self):
        with self.assertRaises(ValueError):
            create_game("Manual", 7, "Triangle")


class TestGameMode(unittest.TestCase):
    # user story 2: choose game mode manual/automated
    def test_manual_mode_creates_manual_game(self):
        game = create_game("Manual", 7, "English")
        self.assertIsInstance(game, ManualGame)
        self.assertEqual(game.mode, "Manual")

    def test_automated_mode_creates_automated_game(self):
        game = create_game("Automated", 7, "Hexagon")
        self.assertIsInstance(game, AutomatedGame)
        self.assertEqual(game.board_type, "Hexagon")

    def test_unknown_mode_rejected(self):
        with self.assertRaises(ValueError):
            create_game("Robot", 7, "English")


class TestNewGame(unittest.TestCase):
    # user story 3: start new game of chosen size and mode
    def test_new_english_game_has_only_center_empty(self):
        game = create_game("Manual", 7, "English")
        self.assertEqual(game.peg_count(), 32)
        self.assertNotIn((3, 3), game.pegs)

    def test_new_hexagon_game_has_only_center_empty(self):
        game = create_game("Automated", 5, "Hexagon")
        self.assertEqual(game.peg_count(), len(game.valid_positions) - 1)
        self.assertNotIn((0, 0), game.pegs)

    def test_new_game_resets_board_after_moves(self):
        game = create_game("Manual", 7, "English")
        game.make_move((5, 3), (3, 3))
        game.start_new_game(7, "English")
        self.assertEqual(game.peg_count(), 32)
        self.assertEqual(game.move_count, 0)


class TestManualMove(unittest.TestCase):
    # user story 4: make move in manual game
    def setUp(self):
        self.game = ManualGame(7, "English")

    def test_valid_jump_updates_board(self):
        self.assertTrue(self.game.make_move((5, 3), (3, 3)))
        self.assertNotIn((5, 3), self.game.pegs)
        self.assertNotIn((4, 3), self.game.pegs)
        self.assertIn((3, 3), self.game.pegs)
        self.assertEqual(self.game.peg_count(), 31)

    def test_jump_onto_occupied_hole_rejected(self):
        before = set(self.game.pegs)
        # (2, 4) already holds peg, so jumping (2, 2) over (2, 3) is illegal
        self.assertFalse(self.game.make_move((2, 2), (2, 4)))
        self.assertEqual(self.game.pegs, before)

    def test_jump_over_empty_hole_rejected(self):
        self.game.make_move((5, 3), (3, 3))
        before = set(self.game.pegs)
        self.assertFalse(self.game.make_move((5, 3), (3, 3)))
        self.assertEqual(self.game.pegs, before)

    def test_diagonal_jump_rejected_on_english_board(self):
        self.game.pegs = {(1, 2), (2, 3)}
        self.assertFalse(self.game.make_move((1, 2), (3, 4)))

    def test_hexagon_diagonal_jump_allowed(self):
        game = ManualGame(5, "Hexagon")
        self.assertTrue(game.make_move((2, -2), (0, 0)))
        self.assertIn((0, 0), game.pegs)


class TestManualGameOver(unittest.TestCase):
    # user story 5: manual game is over
    def test_game_over_when_no_moves(self):
        game = ManualGame(7, "English")
        game.pegs = {(3, 2), (3, 4)}
        self.assertTrue(game.is_game_over())
        self.assertFalse(game.is_win())
        self.assertIn("2", game.result_message())

    def test_win_when_one_peg_left(self):
        game = ManualGame(7, "English")
        game.pegs = {(3, 2), (3, 3)}
        self.assertTrue(game.make_move((3, 2), (3, 4)))
        self.assertTrue(game.is_game_over())
        self.assertTrue(game.is_win())
        self.assertEqual(game.result_title(), "You win!")

    def test_lose_title_when_pegs_left(self):
        game = ManualGame(7, "English")
        game.pegs = {(3, 2), (3, 4)}
        self.assertEqual(game.result_title(), "You lose")

    def test_game_not_over_at_start(self):
        self.assertFalse(ManualGame(7, "Hexagon").is_game_over())


class TestAutomatedMove(unittest.TestCase):
    # user story 6: make move in automated game
    def test_computer_makes_one_legal_move(self):
        game = AutomatedGame(7, "English", seed=1)
        legal = game.get_legal_moves()
        move = game.make_automated_move()
        self.assertIn(move, legal)
        self.assertEqual(game.peg_count(), 31)

    def test_computer_move_on_hexagon_board(self):
        game = AutomatedGame(7, "Hexagon", seed=2)
        self.assertIsNotNone(game.make_automated_move())
        self.assertEqual(game.peg_count(), len(game.valid_positions) - 2)

    def test_no_move_when_game_over(self):
        game = AutomatedGame(7, "English")
        game.pegs = {(0, 2)}
        self.assertIsNone(game.make_automated_move())
        self.assertEqual(game.pegs, {(0, 2)})


class TestAutomatedGameOver(unittest.TestCase):
    # user story 7: automated game is over
    def test_autoplay_runs_until_no_moves(self):
        for board in ("English", "Hexagon", "Diamond"):
            game = AutomatedGame(7, board, seed=3)
            moves = game.play_until_over()
            self.assertTrue(game.is_game_over())
            self.assertEqual(game.move_count, moves)
            # every move removes exactly one peg
            self.assertEqual(game.peg_count(), len(game.valid_positions) - 1 - moves)


class TestRandomize(unittest.TestCase):
    # user story 8: randomize board during manual game
    def test_randomize_keeps_peg_count_and_stays_on_board(self):
        game = ManualGame(7, "English", seed=4)
        game.make_move((5, 3), (3, 3))
        game.randomize_board()
        self.assertEqual(game.peg_count(), 31)
        self.assertTrue(game.pegs <= game.valid_positions)

    def test_randomize_changes_layout(self):
        game = ManualGame(7, "Hexagon", seed=5)
        game.make_move((2, 0), (0, 0))
        before = set(game.pegs)
        game.randomize_board()
        self.assertNotEqual(game.pegs, before)

    def test_randomized_board_still_playable(self):
        game = ManualGame(7, "English", seed=6)
        game.pegs = set(list(sorted(game.valid_positions))[:10])
        game.randomize_board()
        self.assertTrue(game.has_legal_moves())

    def test_periodic_randomization_every_n_moves(self):
        game = ManualGame(7, "English", seed=7, randomize_every=2)
        game.make_move((5, 3), (3, 3))
        after_first = set(game.pegs)
        start, end = game.get_legal_moves()[0]
        game.make_move(start, end)
        # after 2nd move the board was reshuffled so NOT just first layout with one jump applied
        middle = ((start[0] + end[0]) // 2, (start[1] + end[1]) // 2)
        expected_without_shuffle = (after_first - {start, middle}) | {end}
        self.assertNotEqual(game.pegs, expected_without_shuffle)
        self.assertEqual(game.peg_count(), 30)


# sprint 4
import os
import tempfile

from recording import GameRecorder, GameReplayer


def _play_manual(game, randomize_at=()):
    # play a manual game to the end, randomizing after the listed move numbers
    while not game.is_game_over():
        game.make_move(*game.get_legal_moves()[0])
        if game.move_count in randomize_at and not game.is_game_over():
            game.randomize_board()


class RecordReplayTestCase(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".txt")
        os.close(fd)

    def tearDown(self):
        os.remove(self.path)

    def lines(self):
        with open(self.path) as f:
            return [l.strip() for l in f if l.strip() and not l.startswith("#")]


class TestRecordManualGame(RecordReplayTestCase):
    # user story 9: record a game
    def test_header_has_mode_board_and_size(self):
        game = create_game("Manual", 7, "Hexagon")
        GameRecorder(game, self.path)
        self.assertEqual(self.lines()[:3], ["MODE Manual", "BOARD Hexagon", "SIZE 7"])

    def test_every_manual_move_is_recorded(self):
        game = create_game("Manual", 7, "English", seed=1)
        recorder = GameRecorder(game, self.path)
        _play_manual(game)
        recorder.record_result(game)
        moves = [l for l in self.lines() if l.startswith("MOVE")]
        self.assertEqual(len(moves), game.move_count)
        self.assertTrue(self.lines()[-1].startswith("RESULT"))

    def test_randomize_is_recorded_with_peg_layout(self):
        game = create_game("Manual", 7, "English", seed=2)
        GameRecorder(game, self.path)
        game.make_move(*game.get_legal_moves()[0])
        game.randomize_board()
        rand = [l for l in self.lines() if l.startswith("RANDOMIZE")]
        self.assertEqual(len(rand), 1)
        self.assertEqual(len(rand[0].split()) - 1, game.peg_count())

    def test_periodic_randomize_is_recorded(self):
        game = create_game("Manual", 7, "English", seed=3, randomize_every=3)
        GameRecorder(game, self.path)
        for _ in range(3):
            game.make_move(*game.get_legal_moves()[0])
        self.assertTrue(self.lines()[-1].startswith("RANDOMIZE"))

    def test_no_file_written_when_not_recording(self):
        game = create_game("Manual", 7, "English")
        game.make_move(*game.get_legal_moves()[0])
        self.assertIsNone(game.recorder)


class TestRecordAutomatedGame(RecordReplayTestCase):
    def test_every_computer_move_is_recorded(self):
        game = create_game("Automated", 7, "Diamond", seed=4)
        recorder = GameRecorder(game, self.path)
        game.play_until_over()
        recorder.record_result(game)
        lines = self.lines()
        self.assertEqual(lines[0], "MODE Automated")
        self.assertEqual(len([l for l in lines if l.startswith("MOVE")]), game.move_count)


class TestReplay(RecordReplayTestCase):
    # user story 10: replay a recorded game
    def assert_replay_matches(self, game):
        replay = GameReplayer(self.path).play_all()
        self.assertEqual(replay.pegs, game.pegs)
        self.assertEqual(replay.move_count, game.move_count)
        self.assertTrue(replay.is_game_over())

    def test_replay_manual_game(self):
        game = create_game("Manual", 7, "English", seed=5)
        GameRecorder(game, self.path)
        _play_manual(game)
        self.assert_replay_matches(game)

    def test_replay_manual_game_with_randomize(self):
        game = create_game("Manual", 7, "Hexagon", seed=6)
        GameRecorder(game, self.path)
        _play_manual(game, randomize_at=(2, 5))
        self.assertIn("RANDOMIZE", open(self.path).read())
        self.assert_replay_matches(game)

    def test_replay_automated_game(self):
        game = create_game("Automated", 7, "English", seed=7)
        GameRecorder(game, self.path)
        game.play_until_over()
        self.assert_replay_matches(game)

    def test_replay_steps_one_event_at_a_time(self):
        game = create_game("Manual", 7, "English")
        GameRecorder(game, self.path)
        start, end = game.get_legal_moves()[0]
        game.make_move(start, end)
        replayer = GameReplayer(self.path)
        self.assertEqual(replayer.game.peg_count(), 32)
        self.assertEqual(replayer.step(), ("MOVE", (start, end)))
        self.assertEqual(replayer.game.peg_count(), 31)
        self.assertIsNone(replayer.step())

    def test_replay_rejects_bad_file(self):
        with open(self.path, "w") as f:
            f.write("this is not a recording\n")
        with self.assertRaises(ValueError):
            GameReplayer(self.path)

    def test_replay_rejects_illegal_move(self):
        with open(self.path, "w") as f:
            f.write("MODE Manual\nBOARD English\nSIZE 7\nMOVE 0 0 0 2\n")
        with self.assertRaises(ValueError):
            GameReplayer(self.path).play_all()


# sprint 5
import random


class TestCoverageGaps(RecordReplayTestCase):
    # lines the sprint 4 coverage run showed were never executed
    def test_position_queries(self):
        game = create_game("Manual", 7, "English")
        self.assertTrue(game.is_valid_position((3, 3)))
        self.assertFalse(game.is_valid_position((0, 0)))   # English corner
        self.assertFalse(game.is_occupied(game.center()))
        self.assertTrue(game.is_occupied((0, 3)))

    def test_win_message(self):
        game = create_game("Manual", 7, "English")
        game.pegs = {(3, 3)}
        self.assertTrue(game.is_win())
        self.assertEqual(game.result_title(), "You win!")
        self.assertIn("solved", game.result_message())

    def test_default_file_names_are_unique(self):
        old = os.getcwd()
        with tempfile.TemporaryDirectory() as folder:
            os.chdir(folder)
            try:
                game = create_game("Manual", 7, "English")
                first = GameRecorder(game).path
                second = GameRecorder(game).path
                self.assertNotEqual(first, second)
                self.assertTrue(os.path.exists(first) and os.path.exists(second))
            finally:
                os.chdir(old)

    def test_result_line_is_read_back(self):
        game = create_game("Automated", 5, "Diamond", seed=8)
        recorder = GameRecorder(game, self.path)
        game.play_until_over()
        recorder.record_result(game)
        recorder.record_result(game)          # second call must not add a line
        self.assertEqual(sum(l.startswith("RESULT") for l in self.lines()), 1)
        replayer = GameReplayer(self.path)
        self.assertEqual(replayer.result[1], game.peg_count())

    def test_missing_header_rejected(self):
        with open(self.path, "w") as f:
            f.write("MODE Manual\nSIZE 7\n")
        with self.assertRaises(ValueError):
            GameReplayer(self.path)

    def test_randomize_off_board_rejected(self):
        with open(self.path, "w") as f:
            f.write("MODE Manual\nBOARD English\nSIZE 7\nRANDOMIZE 0,0 3,3\n")
        with self.assertRaises(ValueError):
            GameReplayer(self.path).play_all()


class TestFuzz(RecordReplayTestCase):
    # simple fuzzing: many random games and random garbage files
    def test_random_games_keep_invariants_and_replay(self):
        rng = random.Random(2026)
        for _ in range(150):
            board = rng.choice(["English", "Hexagon", "Diamond"])
            size = rng.choice([5, 7, 9])
            game = create_game("Manual", size, board, seed=rng.random(),
                               randomize_every=rng.choice([0, 0, 2, 3]))
            GameRecorder(game, self.path)
            start_pegs = game.peg_count()
            while not game.is_game_over():
                before = game.peg_count()
                self.assertTrue(game.make_move(*rng.choice(game.get_legal_moves())))
                self.assertEqual(game.peg_count(), before - 1)
                self.assertTrue(game.pegs <= game.valid_positions)
            self.assertEqual(game.peg_count(), start_pegs - game.move_count)
            self.assertEqual(GameReplayer(self.path).play_all().pegs, game.pegs)

    def test_garbage_recordings_only_raise_value_error(self):
        rng = random.Random(7)
        words = ["MODE", "BOARD", "SIZE", "MOVE", "RANDOMIZE", "RESULT",
                 "Manual", "English", "7", "-3", "x", "1,2", "999", ""]
        for _ in range(300):
            lines = [" ".join(rng.choice(words) for _ in range(rng.randint(0, 5)))
                     for _ in range(rng.randint(0, 6))]
            with open(self.path, "w") as f:
                f.write("\n".join(lines))
            try:
                GameReplayer(self.path).play_all()
            except ValueError:
                pass   # rejecting a bad file is the correct behavior


if __name__ == "__main__":
    unittest.main()






