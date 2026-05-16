/**
 * Tic Tac Toe Game Page
 */
import { useState, useEffect } from "react";
import { GameBoard } from "../components/tictactoe/GameBoard";
import { GameInfo } from "../components/tictactoe/GameInfo";
import { GameStatsComponent } from "../components/tictactoe/GameStats";
import { tictactoeAPI } from "../lib/tictactoeAPI";
import { GameStateResponse, Difficulty } from "../types/tictactoe";

export default function TicTacToePage() {
  const [gameState, setGameState] = useState<GameStateResponse | null>(null);
  const [gameId, setGameId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [difficulty, setDifficulty] = useState<Difficulty>("hard");
  const [isThinking, setIsThinking] = useState(false);
  const [statsRefresh, setStatsRefresh] = useState(0);

  // Start new game on component mount
  useEffect(() => {
    startNewGame();
  }, []);

  const startNewGame = async () => {
    try {
      setLoading(true);
      setError(null);
      setIsThinking(false);

      const response = await tictactoeAPI.startNewGame(difficulty);

      setGameId(response.game_id);
      setGameState(response.game_state);
    } catch (err) {
      const errorMsg =
        err instanceof Error ? err.message : "Failed to start game";
      setError(errorMsg);
      console.error("Error starting game:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleCellClick = async (position: number) => {
    if (!gameId || !gameState || gameState.game_state !== "in_progress") {
      return;
    }

    // Check if cell is already occupied
    if (gameState.board[position] !== "") {
      setError("Cell already occupied!");
      setTimeout(() => setError(null), 2000);
      return;
    }

    try {
      setLoading(true);
      setIsThinking(true);
      setError(null);

      const response = await tictactoeAPI.makeMove(gameId, position);

      if (!response.success) {
        setError(response.message);
        return;
      }

      setGameState(response.game_state);
      
      // Refresh stats if game ended
      if (response.game_state.game_state !== "in_progress") {
        setStatsRefresh(prev => prev + 1);
      }
    } catch (err) {
      const errorMsg =
        err instanceof Error ? err.message : "Failed to make move";
      setError(errorMsg);
      console.error("Error making move:", err);
    } finally {
      setLoading(false);
      setIsThinking(false);
    }
  };

  const handleReset = async () => {
    if (!gameId || !gameState) {
      startNewGame();
      return;
    }

    try {
      setLoading(true);
      setError(null);
      setIsThinking(false);

      const response = await tictactoeAPI.resetGame(gameId);
      setGameState(response);
      setStatsRefresh(prev => prev + 1);
    } catch (err) {
      const errorMsg =
        err instanceof Error ? err.message : "Failed to reset game";
      setError(errorMsg);
      console.error("Error resetting game:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleChangeDifficulty = (newDifficulty: Difficulty) => {
    setDifficulty(newDifficulty);
  };

  return (
    <div className="min-h-screen bg-white py-12 px-4">
      <div className="max-w-2xl mx-auto">
        {/* Header */}
        <div className="text-center mb-10">
          <h1 className="text-4xl font-bold text-gray-800 mb-2">
            🎮 Tic Tac Toe vs AI
          </h1>
          <p className="text-gray-600">
            Challenge the AI with Minimax algorithm
          </p>
        </div>

        {/* Game Info */}
        {gameState && (
          <GameInfo gameState={gameState} isLoading={isThinking} error={error} />
        )}

        {/* Loading State */}
        {!gameState && loading && (
          <div className="bg-gray-50 rounded-lg p-6 shadow mb-8 text-center">
            <div className="flex justify-center mb-4">
              <div className="animate-spin h-8 w-8 border-4 border-blue-600 border-t-transparent rounded-full"></div>
            </div>
            <p className="text-gray-600 font-semibold">Initializing game...</p>
          </div>
        )}

        {/* Error State */}
        {error && !gameState && (
          <div className="bg-red-50 rounded-lg p-6 shadow mb-8 text-center">
            <p className="text-red-600 font-semibold mb-3">{error}</p>
            <button
              onClick={startNewGame}
              className="px-4 py-2 bg-red-600 text-white rounded font-semibold hover:bg-red-700"
            >
              Retry
            </button>
          </div>
        )}

        {/* Game Board */}
        {gameState && (
          <GameBoard
            gameState={gameState}
            onCellClick={handleCellClick}
            isDisabled={loading || gameState.game_state !== "in_progress"}
          />
        )}

        {/* Controls */}
        <div className="flex gap-4 mb-8 flex-wrap justify-center">
          <button
            onClick={handleReset}
            disabled={loading}
            className="px-6 py-3 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed shadow-md"
          >
            New Game
          </button>
        </div>

        {/* Difficulty Selector */}
        <div className="mb-8 bg-white rounded-lg p-6 shadow">
          <h3 className="text-lg font-semibold mb-4 text-gray-800">
            Choose Difficulty
          </h3>
          <div className="flex gap-4 flex-wrap">
            {(["easy", "medium", "hard"] as Difficulty[]).map((diff) => (
              <button
                key={diff}
                onClick={() => handleChangeDifficulty(diff)}
                disabled={
                  loading || gameState?.game_state !== "in_progress"
                }
                className={`
                  px-6 py-2 rounded-lg font-semibold transition-all
                  ${
                    difficulty === diff
                      ? "bg-purple-600 text-white shadow-lg scale-105"
                      : "bg-gray-100 text-gray-700 hover:bg-gray-200"
                  }
                  disabled:opacity-50 disabled:cursor-not-allowed
                `}
              >
                {diff.charAt(0).toUpperCase() + diff.slice(1)}
              </button>
            ))}
          </div>
          <p className="text-sm text-gray-600 mt-3">
            {difficulty === "easy" &&
              "🟢 Easy: AI makes semi-random moves"}
            {difficulty === "medium" &&
              "🟡 Medium: AI uses strategic positioning"}
            {difficulty === "hard" &&
              "🔴 Hard: AI uses perfect Minimax algorithm"}
          </p>
        </div>

        {/* Game Statistics */}
        <GameStatsComponent refreshTrigger={statsRefresh} />

        {/* Footer Info */}
        <div className="mt-10 text-center text-gray-600 text-sm">
          <p>
            You play as <strong>X</strong>, AI plays as <strong>O</strong>
          </p>
          <p className="mt-2">
            AI uses Minimax algorithm with difficulty-based variations
          </p>
        </div>
      </div>
    </div>
  );
}
