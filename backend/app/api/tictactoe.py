"""Tic Tac Toe API routes."""
import logging
import uuid
from fastapi import APIRouter, HTTPException, Depends
from app.core.security import get_current_user
from app.games.schemas import NewGameRequest, GameStateResponse, MoveResponse, PlayerMove, GameStats, NewGameResponse
from app.games.service import ttt_service

router = APIRouter(prefix="/api/games/tictactoe", tags=["tictactoe"])
logger = logging.getLogger(__name__)


@router.post("/new", response_model=NewGameResponse)
async def start_new_game(
    request: NewGameRequest,
    current_user=Depends(get_current_user),
) -> NewGameResponse:
    """Start a new Tic Tac Toe game."""
    game_id = str(uuid.uuid4())
    logger.info(f"User {current_user.id} started new game {game_id}")

    try:
        game_state = ttt_service.create_game(game_id, request.difficulty)
        return NewGameResponse(game_id=game_id, game_state=game_state)
    except Exception as e:
        logger.error(f"Error creating game: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{game_id}", response_model=GameStateResponse)
async def get_game_state(
    game_id: str,
    current_user=Depends(get_current_user),
) -> GameStateResponse:
    """Get current game state."""
    response = ttt_service.get_game_state(game_id)
    if not response:
        raise HTTPException(status_code=404, detail="Game not found")

    return response


@router.post("/{game_id}/move", response_model=MoveResponse)
async def make_move(
    game_id: str,
    move: PlayerMove,
    current_user=Depends(get_current_user),
) -> MoveResponse:
    """Make a player move."""
    logger.debug(f"User {current_user.id} playing in game {game_id} at position {move.position}")

    try:
        response = ttt_service.make_player_move(game_id, move.position)
        if response is None:
            raise HTTPException(status_code=404, detail="Game not found")

        return response
    except Exception as e:
        logger.error(f"Error making move: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{game_id}/reset", response_model=GameStateResponse)
async def reset_game(
    game_id: str,
    current_user=Depends(get_current_user),
) -> GameStateResponse:
    """Reset a game."""
    logger.info(f"User {current_user.id} reset game {game_id}")

    response = ttt_service.reset_game(game_id)
    if not response:
        raise HTTPException(status_code=404, detail="Game not found")

    return response


@router.get("/stats/summary", response_model=GameStats)
async def get_game_stats(
    current_user=Depends(get_current_user),
) -> GameStats:
    """Get game statistics."""
    stats = ttt_service.get_stats()
    return GameStats(**stats)
