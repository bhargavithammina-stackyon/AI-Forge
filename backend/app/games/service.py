"""Tic Tac Toe game service."""
import logging
from typing import Dict, Optional
from app.games.tic_tac_toe_engine import TicTacToeEngine, Player, GameState
from app.games.schemas import GameStateResponse, MoveResponse

logger = logging.getLogger(__name__)


class TicTacToeService:
    """Service for managing Tic Tac Toe games."""

    def __init__(self):
        """Initialize service with game storage."""
        self.games: Dict[str, TicTacToeEngine] = {}
        self.game_stats = {
            "total_games": 0,
            "human_wins": 0,
            "ai_wins": 0,
            "draws": 0,
        }

    def create_game(self, game_id: str, difficulty: str = "hard") -> GameStateResponse:
        """Create a new game."""
        if game_id in self.games:
            logger.warning(f"Game {game_id} already exists, resetting")

        self.games[game_id] = TicTacToeEngine(difficulty=difficulty)
        self.game_stats["total_games"] += 1
        logger.info(f"Created new game {game_id} with difficulty {difficulty}")

        return self._get_game_state_response(game_id)

    def _get_game(self, game_id: str) -> Optional[TicTacToeEngine]:
        """Get game by ID."""
        if game_id not in self.games:
            logger.warning(f"Game {game_id} not found")
            return None
        return self.games[game_id]

    def get_game_state(self, game_id: str) -> Optional[GameStateResponse]:
        """Get current game state."""
        game = self._get_game(game_id)
        if not game:
            return None

        return self._get_game_state_response(game_id)

    def _get_game_state_response(self, game_id: str) -> GameStateResponse:
        """Convert game state to response object."""
        game = self.games[game_id]
        game.get_game_state()  # Update game state

        return GameStateResponse(
            board=game.get_board(),
            board_2d=game.get_board_2d(),
            game_state=game.get_game_state().value,
            winner=game.winner,
            move_count=game.move_count,
            difficulty=game.difficulty,
        )

    def make_player_move(self, game_id: str, position: int) -> Optional[MoveResponse]:
        """
        Process a player move and generate AI response.
        
        Returns:
            MoveResponse or None if game not found
        """
        game = self._get_game(game_id)
        if not game:
            return None

        # Check if game is already over
        if game.game_over:
            return MoveResponse(
                success=False,
                human_move_position=None,
                ai_move_position=None,
                game_state=self._get_game_state_response(game_id),
                message="Game is already over",
            )

        # Validate player move
        if not game.is_valid_move(position):
            return MoveResponse(
                success=False,
                human_move_position=None,
                ai_move_position=None,
                game_state=self._get_game_state_response(game_id),
                message=f"Invalid move at position {position}",
            )

        # Make player move
        game.make_move(position, Player.HUMAN)
        player_state = game.get_game_state()

        # Check if game ended after player move
        ai_move_position = -1
        if player_state == GameState.IN_PROGRESS:
            # Make AI move
            ai_move_position = game.make_ai_move()
            game.get_game_state()  # Update game state

        # Record stats if game ended
        if game.game_over:
            if game.get_game_state() == GameState.HUMAN_WIN:
                self.game_stats["human_wins"] += 1
            elif game.get_game_state() == GameState.AI_WIN:
                self.game_stats["ai_wins"] += 1
            else:
                self.game_stats["draws"] += 1

        game_state = game.get_game_state()
        message = f"Human played at {position}"
        if ai_move_position >= 0:
            message += f", AI played at {ai_move_position}"

        return MoveResponse(
            success=True,
            human_move_position=position,
            ai_move_position=ai_move_position,
            game_state=self._get_game_state_response(game_id),
            message=message,
        )

    def reset_game(self, game_id: str) -> Optional[GameStateResponse]:
        """Reset an existing game."""
        game = self._get_game(game_id)
        if not game:
            return None

        difficulty = game.difficulty
        game.reset()
        logger.info(f"Reset game {game_id}")

        return self._get_game_state_response(game_id)

    def get_stats(self) -> dict:
        """Get game statistics."""
        total = self.game_stats["total_games"]
        if total == 0:
            return {
                **self.game_stats,
                "win_rate": 0.0,
            }

        human_wins = self.game_stats["human_wins"]
        win_rate = (human_wins / total) * 100

        return {
            **self.game_stats,
            "win_rate": round(win_rate, 2),
        }


# Global service instance
ttt_service = TicTacToeService()
