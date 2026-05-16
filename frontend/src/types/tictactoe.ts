/**
 * Tic Tac Toe types
 */

export type GameState = "in_progress" | "human_win" | "ai_win" | "draw";
export type Difficulty = "easy" | "medium" | "hard";

export interface GameStateResponse {
  board: string[];
  board_2d: string[][];
  game_state: GameState;
  winner: string | null;
  move_count: number;
  difficulty: Difficulty;
}

export interface NewGameResponse {
  game_id: string;
  game_state: GameStateResponse;
}

export interface MoveResponse {
  success: boolean;
  human_move_position: number | null;
  ai_move_position: number | null;
  game_state: GameStateResponse;
  message: string;
}

export interface PlayerMove {
  position: number;
}

export interface NewGameRequest {
  difficulty: Difficulty;
}

export interface GameStats {
  total_games: number;
  human_wins: number;
  ai_wins: number;
  draws: number;
  win_rate: number;
}
