"""
Tic Tac Toe game engine with Minimax AI algorithm.
"""
from enum import Enum
from typing import Optional, List, Tuple
import copy


class Player(str, Enum):
    """Players in the game."""
    HUMAN = "X"
    AI = "O"
    EMPTY = ""


class GameState(str, Enum):
    """Game state enum."""
    IN_PROGRESS = "in_progress"
    HUMAN_WIN = "human_win"
    AI_WIN = "ai_win"
    DRAW = "draw"


class TicTacToeEngine:
    """Game engine for Tic Tac Toe with Minimax AI."""

    def __init__(self, difficulty: str = "hard"):
        """
        Initialize a new game.
        
        Args:
            difficulty: "easy", "medium", or "hard"
        """
        self.board: List[str] = [""] * 9  # 3x3 flattened to 1D array
        self.current_player = Player.HUMAN
        self.difficulty = difficulty
        self.move_count = 0
        self.game_over = False
        self.winner: Optional[str] = None

    def get_board(self) -> List[str]:
        """Get current board state."""
        return copy.deepcopy(self.board)

    def get_board_2d(self) -> List[List[str]]:
        """Get board as 2D array for easier visualization."""
        return [self.board[i:i+3] for i in range(0, 9, 3)]

    def is_valid_move(self, position: int) -> bool:
        """Check if a move at position is valid."""
        if not (0 <= position < 9):
            return False
        return self.board[position] == ""

    def make_move(self, position: int, player: Player) -> bool:
        """
        Make a move on the board.
        
        Args:
            position: Board position (0-8)
            player: Player making the move
            
        Returns:
            True if move was valid, False otherwise
        """
        if not self.is_valid_move(position):
            return False

        self.board[position] = player.value
        self.move_count += 1
        return True

    def check_winner(self) -> Optional[str]:
        """
        Check if there's a winner.
        
        Returns:
            Winner symbol (X or O) or None
        """
        # All winning combinations
        winning_combos = [
            [0, 1, 2], [3, 4, 5], [6, 7, 8],  # Rows
            [0, 3, 6], [1, 4, 7], [2, 5, 8],  # Columns
            [0, 4, 8], [2, 4, 6],              # Diagonals
        ]

        for combo in winning_combos:
            if (
                self.board[combo[0]]
                and self.board[combo[0]] == self.board[combo[1]] == self.board[combo[2]]
            ):
                return self.board[combo[0]]

        return None

    def get_game_state(self) -> GameState:
        """Get current game state."""
        if self.game_over:
            if self.winner == Player.HUMAN.value:
                return GameState.HUMAN_WIN
            elif self.winner == Player.AI.value:
                return GameState.AI_WIN
            else:
                return GameState.DRAW

        winner = self.check_winner()
        if winner == Player.HUMAN.value:
            self.game_over = True
            self.winner = winner
            return GameState.HUMAN_WIN
        elif winner == Player.AI.value:
            self.game_over = True
            self.winner = winner
            return GameState.AI_WIN

        if self.move_count == 9:
            self.game_over = True
            return GameState.DRAW

        return GameState.IN_PROGRESS

    def get_available_moves(self) -> List[int]:
        """Get list of available move positions."""
        return [i for i in range(9) if self.board[i] == ""]

    def minimax(
        self, board: List[str], depth: int, is_maximizing: bool
    ) -> int:
        """
        Minimax algorithm for optimal move selection.
        
        Args:
            board: Current board state
            depth: Current recursion depth
            is_maximizing: Whether maximizing (AI) or minimizing (Human)
            
        Returns:
            Score of the position
        """
        # Check terminal states
        # Check for AI win
        if self._check_winner_quick(board, Player.AI.value):
            return 10 - depth  # Prefer faster wins

        # Check for human win
        if self._check_winner_quick(board, Player.HUMAN.value):
            return depth - 10  # Prefer slower losses

        # Check for draw
        if not any(cell == "" for cell in board):
            return 0

        if is_maximizing:
            # AI's turn - maximize score
            max_score = float("-inf")
            for i in range(9):
                if board[i] == "":
                    board[i] = Player.AI.value
                    score = self.minimax(board, depth + 1, False)
                    board[i] = ""
                    max_score = max(score, max_score)
            return max_score
        else:
            # Human's turn - minimize score
            min_score = float("inf")
            for i in range(9):
                if board[i] == "":
                    board[i] = Player.HUMAN.value
                    score = self.minimax(board, depth + 1, True)
                    board[i] = ""
                    min_score = min(score, min_score)
            return min_score

    def _check_winner_quick(self, board: List[str], player: str) -> bool:
        """Quick check if player has won."""
        winning_combos = [
            [0, 1, 2], [3, 4, 5], [6, 7, 8],
            [0, 3, 6], [1, 4, 7], [2, 5, 8],
            [0, 4, 8], [2, 4, 6],
        ]
        for combo in winning_combos:
            if all(board[i] == player for i in combo):
                return True
        return False

    def get_best_move(self) -> int:
        """
        Get the best move for AI based on difficulty level.
        
        Returns:
            Best board position (0-8)
        """
        available = self.get_available_moves()

        if not available:
            return -1

        # Adjust difficulty
        if self.difficulty == "easy":
            # 50% random, 50% best
            import random
            if random.random() < 0.5:
                return random.choice(available)

        if self.difficulty == "medium":
            # Prioritize center and corners, but not always optimal
            import random
            priority_moves = [4, 0, 2, 6, 8, 1, 3, 5, 7]  # center, corners, edges
            for move in priority_moves:
                if move in available:
                    if random.random() < 0.7:  # 70% pick priority move
                        return move

        # Hard mode - full minimax
        best_score = float("-inf")
        best_move = available[0]

        for move in available:
            self.board[move] = Player.AI.value
            score = self.minimax(self.board, 0, False)
            self.board[move] = ""

            if score > best_score:
                best_score = score
                best_move = move

        return best_move

    def make_ai_move(self) -> int:
        """
        Make the AI's move.
        
        Returns:
            Position of AI's move or -1 if game is over
        """
        if self.game_over or self.get_game_state() != GameState.IN_PROGRESS:
            return -1

        move = self.get_best_move()
        if move >= 0:
            self.make_move(move, Player.AI)
            self.get_game_state()

        return move

    def reset(self):
        """Reset the game."""
        self.board = [""] * 9
        self.current_player = Player.HUMAN
        self.move_count = 0
        self.game_over = False
        self.winner = None

    def to_dict(self) -> dict:
        """Convert game state to dictionary."""
        return {
            "board": self.board,
            "board_2d": self.get_board_2d(),
            "game_state": self.get_game_state().value,
            "winner": self.winner,
            "move_count": self.move_count,
            "difficulty": self.difficulty,
        }
