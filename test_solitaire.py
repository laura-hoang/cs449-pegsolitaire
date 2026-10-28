import unittest
from game_logic import SolitaireGame

class TestSolitaireGame(unittest.TestCase):

    def test_make_move_valid_jump(self):
        """Test 1: Verify that make_move correctly updates the board state for a valid jump."""
        # Initialize standard 7x7 English board setup
        game = SolitaireGame("English", 7)
        
        # In standard English initial setup:
        # (5, 3) contains a peg (1)
        # (4, 3) contains a peg (1)
        # (3, 3) is the empty center space (0)
        start_r, start_c = 5, 3
        mid_r, mid_c = 4, 3
        end_r, end_c = 3, 3

        # Execute move from (5,3) jumping over (4,3) to (3,3)
        success = game.make_move(start_r, start_c, end_r, end_c)

        # Assert move was successful and board states were updated correctly
        self.assertTrue(success)
        self.assertEqual(game.board[start_r][start_c], 0)  # Source peg removed
        self.assertEqual(game.board[mid_r][mid_c], 0)      # Jumped peg removed
        self.assertEqual(game.board[end_r][end_c], 1)        # Destination filled

    def test_check_game_over_no_valid_moves(self):
        """Test 2: Verify check_game_over returns True when no valid moves remain."""
        game = SolitaireGame("English", 7)
        
        # Override board to a state with isolated pegs and no valid jumps
        game.board = [
            [-1, -1, 0, 0, 0, -1, -1],
            [-1, -1, 0, 0, 0, -1, -1],
            [ 0,  0, 0, 0, 0,  0,  0],
            [ 0,  0, 1, 0, 1,  0,  0],  # Two isolated pegs separated by space
            [ 0,  0, 0, 0, 0,  0,  0],
            [-1, -1, 0, 0, 0, -1, -1],
            [-1, -1, 0, 0, 0, -1, -1]
        ]

        # Verify that check_game_over evaluates to True
        is_over = game.check_game_over()
        self.assertTrue(is_over)

if __name__ == "__main__":
    unittest.main()