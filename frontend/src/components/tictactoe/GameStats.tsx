/**
 * Game Stats Component - displays overall game statistics
 */
import { FC, useEffect, useState } from "react";
import { GameStats } from "../../types/tictactoe";
import { tictactoeAPI } from "../../lib/tictactoeAPI";

interface GameStatsComponentProps {
  refreshTrigger?: number;
}

export const GameStatsComponent: FC<GameStatsComponentProps> = ({ refreshTrigger = 0 }) => {
  const [stats, setStats] = useState<GameStats | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadStats();
  }, [refreshTrigger]);

  const loadStats = async () => {
    try {
      setLoading(true);
      const data = await tictactoeAPI.getStats();
      setStats(data);
    } catch (error) {
      console.error("Failed to load stats:", error);
    } finally {
      setLoading(false);
    }
  };

  if (loading || !stats) {
    return (
      <div className="bg-gray-100 rounded-lg p-4 text-center text-gray-600">
        Loading statistics...
      </div>
    );
  }

  const total = stats.total_games;

  return (
    <div className="bg-gray-50 rounded-lg p-6 shadow">
      <h3 className="text-lg font-semibold mb-4 text-gray-800">
        📊 Game Statistics
      </h3>

      {total === 0 ? (
        <p className="text-gray-600 text-center">No games played yet</p>
      ) : (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
          <div className="bg-white rounded p-3 shadow-sm">
            <div className="text-gray-600 text-sm">Total Games</div>
            <div className="text-2xl font-bold text-gray-800">{total}</div>
          </div>

          <div className="bg-green-50 rounded p-3 shadow-sm">
            <div className="text-green-600 text-sm">Your Wins</div>
            <div className="text-2xl font-bold text-green-700">
              {stats.human_wins}
            </div>
          </div>

          <div className="bg-red-50 rounded p-3 shadow-sm">
            <div className="text-red-600 text-sm">AI Wins</div>
            <div className="text-2xl font-bold text-red-700">
              {stats.ai_wins}
            </div>
          </div>

          <div className="bg-yellow-50 rounded p-3 shadow-sm">
            <div className="text-yellow-600 text-sm">Draws</div>
            <div className="text-2xl font-bold text-yellow-700">
              {stats.draws}
            </div>
          </div>

          <div className="bg-blue-50 rounded p-3 shadow-sm">
            <div className="text-blue-600 text-sm">Win Rate</div>
            <div className="text-2xl font-bold text-blue-700">
              {stats.win_rate.toFixed(1)}%
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
