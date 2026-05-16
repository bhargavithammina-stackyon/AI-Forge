/**
 * Tic Tac Toe API client
 */
import { API_BASE } from "./apiClient";
import {
  GameStateResponse,
  MoveResponse,
  PlayerMove,
  NewGameRequest,
  GameStats,
  Difficulty,
  NewGameResponse,
} from "../types/tictactoe";

const BASE_PATH = "/api/games/tictactoe";
const TOKEN_KEY = "stackyon_auth_token";

const authHeader = () => ({
  "Content-Type": "application/json",
  Authorization: `Bearer ${localStorage.getItem(TOKEN_KEY) || ""}`,
});

const authHeaderNoContent = () => ({
  Authorization: `Bearer ${localStorage.getItem(TOKEN_KEY) || ""}`,
});

export const tictactoeAPI = {
  startNewGame: async (difficulty: Difficulty): Promise<NewGameResponse> => {
    const response = await fetch(`${API_BASE.toString()}${BASE_PATH}/new`, {
      method: "POST",
      headers: authHeader(),
      body: JSON.stringify({ difficulty } as NewGameRequest),
    });
    if (!response.ok) throw new Error(`Failed to start game: ${response.statusText}`);
    return response.json();
  },

  getGameState: async (gameId: string): Promise<GameStateResponse> => {
    const response = await fetch(`${API_BASE.toString()}${BASE_PATH}/${gameId}`, {
      method: "GET",
      headers: authHeaderNoContent(),
    });
    if (!response.ok) throw new Error(`Failed to get game state: ${response.statusText}`);
    return response.json();
  },

  makeMove: async (gameId: string, position: number): Promise<MoveResponse> => {
    const response = await fetch(`${API_BASE.toString()}${BASE_PATH}/${gameId}/move`, {
      method: "POST",
      headers: authHeader(),
      body: JSON.stringify({ position } as PlayerMove),
    });
    if (!response.ok) throw new Error(`Failed to make move: ${response.statusText}`);
    return response.json();
  },

  resetGame: async (gameId: string): Promise<GameStateResponse> => {
    const response = await fetch(`${API_BASE.toString()}${BASE_PATH}/${gameId}/reset`, {
      method: "POST",
      headers: authHeaderNoContent(),
    });
    if (!response.ok) throw new Error(`Failed to reset game: ${response.statusText}`);
    return response.json();
  },

  getStats: async (): Promise<GameStats> => {
    const response = await fetch(`${API_BASE.toString()}${BASE_PATH}/stats/summary`, {
      method: "GET",
      headers: authHeaderNoContent(),
    });
    if (!response.ok) throw new Error(`Failed to get stats: ${response.statusText}`);

    return response.json();
  },
};
