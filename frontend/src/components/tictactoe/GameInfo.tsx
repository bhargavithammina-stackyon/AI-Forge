/**
 * Game Info Component - displays game status, turn, and winner
 */
import { FC } from "react";
import { GameStateResponse, GameState } from "../../types/tictactoe";

interface GameInfoProps {
  gameState: GameStateResponse;
  isLoading: boolean;
  error: string | null;
}

export const GameInfo: FC<GameInfoProps> = ({
  gameState,
  isLoading,
  error,
}) => {
  const getStatusDisplay = (): {
    text: string;
    color: string;
    icon: string;
  } => {
    const state = gameState.game_state as GameState;

    switch (state) {
      case "in_progress":
        return {
          text: `Your Turn (You are X)`,
          color: "text-blue-600",
          icon: "🎮",
        };
      case "human_win":
        return {
          text: "🎉 You Win!",
          color: "text-green-600",
          icon: "🏆",
        };
      case "ai_win":
        return {
          text: "🤖 AI Wins!",
          color: "text-red-600",
          icon: "🎯",
        };
      case "draw":
        return {
          text: "Draw!",
          color: "text-yellow-600",
          icon: "🤝",
        };
      default:
        return {
          text: "Game State Unknown",
          color: "text-gray-600",
          icon: "❓",
        };
    }
  };

  const status = getStatusDisplay();

  return (
    <div className="mb-8">
      <div className="bg-gradient-to-r from-purple-50 to-blue-50 rounded-lg p-6 shadow">
        {error && (
          <div className="mb-4 p-3 bg-red-100 text-red-700 rounded">
            {error}
          </div>
        )}

        <div className="flex items-center justify-between mb-4">
          <div className={`text-3xl font-bold ${status.color}`}>
            <span className="mr-2">{status.icon}</span>
            {status.text}
          </div>
          {isLoading && (
            <div className="flex items-center gap-2">
              <div className="animate-spin h-5 w-5 border-2 border-blue-600 border-t-transparent rounded-full"></div>
              <span className="text-sm text-gray-600">AI thinking...</span>
            </div>
          )}
        </div>

        <div className="grid grid-cols-3 gap-4 text-sm">
          <div>
            <span className="text-gray-600">Moves Played:</span>
            <p className="text-lg font-semibold text-gray-800">
              {gameState.move_count}
            </p>
          </div>
          <div>
            <span className="text-gray-600">Difficulty:</span>
            <p className="text-lg font-semibold text-gray-800 capitalize">
              {gameState.difficulty}
            </p>
          </div>
          <div>
            <span className="text-gray-600">Winner:</span>
            <p className="text-lg font-semibold text-gray-800">
              {gameState.winner || "-"}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
