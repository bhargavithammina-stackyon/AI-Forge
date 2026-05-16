/**
 * Game Board Component - displays the 3x3 Tic Tac Toe board
 */
import { FC } from "react";
import { GameStateResponse } from "../../types/tictactoe";

interface GameBoardProps {
  gameState: GameStateResponse;
  onCellClick: (position: number) => void;
  isDisabled: boolean;
}

export const GameBoard: FC<GameBoardProps> = ({
  gameState,
  onCellClick,
  isDisabled,
}) => {
  const board = gameState.board_2d;

  return (
    <div className="flex justify-center mb-8">
      <div className="grid grid-cols-3 gap-2 bg-gray-200 p-4 rounded-lg shadow-lg">
        {board.flat().map((cell, index) => {
          const isX = cell === "X";
          const isO = cell === "O";
          const isEmpty = cell === "";

          return (
            <button
              key={index}
              onClick={() => onCellClick(index)}
              disabled={isDisabled || !isEmpty}
              className={`
                w-20 h-20 text-4xl font-bold rounded-lg transition-all duration-200
                ${isEmpty && !isDisabled
                  ? "bg-white hover:bg-blue-50 cursor-pointer"
                  : "bg-white cursor-not-allowed"
                }
                ${isX ? "text-blue-600" : isO ? "text-red-600" : "text-gray-300"}
                ${!isEmpty ? "shadow-md" : "shadow"}
                border-2 border-gray-300
                hover:shadow-lg
              `}
            >
              {cell}
            </button>
          );
        })}
      </div>
    </div>
  );
};
