"""Schemas for Tic Tac Toe API."""
from pydantic import BaseModel, Field
from typing import List, Optional


class PlayerMove(BaseModel):
    """Player move request."""
    position: int = Field(..., ge=0, le=8, description="Board position 0-8")


class GameStateResponse(BaseModel):
    """Game state response."""
    board: List[str] = Field(..., description="Flattened board state (9 items)")
    board_2d: List[List[str]] = Field(..., description="2D board representation")
    game_state: str = Field(..., description="Game state: in_progress, human_win, ai_win, draw")
    winner: Optional[str] = Field(None, description="Winner symbol (X or O)")
    move_count: int = Field(..., description="Total moves made")
    difficulty: str = Field(..., description="Game difficulty level")


class MoveResponse(BaseModel):
    """Response after a move."""
    success: bool = Field(..., description="Whether move was successful")
    human_move_position: Optional[int] = Field(None, description="Position of human move")
    ai_move_position: Optional[int] = Field(None, description="Position of AI move (-1 if game over)")
    game_state: GameStateResponse = Field(..., description="Updated game state")
    message: str = Field(..., description="Status message")


class GameStats(BaseModel):
    """Game statistics."""
    total_games: int = Field(..., description="Total games played")
    human_wins: int = Field(..., description="Human wins")
    ai_wins: int = Field(..., description="AI wins")
    draws: int = Field(..., description="Draws")
    win_rate: float = Field(..., description="Human win percentage")


class NewGameRequest(BaseModel):
    """Request to start a new game."""
    difficulty: str = Field(default="hard", description="Game difficulty: easy, medium, hard")


class NewGameResponse(BaseModel):
    """Response after starting a new game."""
    game_id: str = Field(..., description="Unique game identifier")
    game_state: GameStateResponse = Field(..., description="Initial game state")
