# Tic Tac Toe AI Agent - Complete Implementation Guide

## 🎮 Overview

A full-stack Tic Tac Toe application with an intelligent AI opponent using the **Minimax algorithm**. The user plays as X, the AI plays as O.

**Features:**
- ✅ Responsive React + TypeScript + Tailwind CSS frontend
- ✅ FastAPI backend with async routes
- ✅ Minimax AI algorithm with difficulty levels (Easy/Medium/Hard)
- ✅ Game state persistence in memory
- ✅ Real-time game statistics tracking
- ✅ Clean modular architecture
- ✅ Strong type safety (TypeScript + Pydantic)
- ✅ Production-ready error handling

---

## 📁 Project Structure

### Backend Structure
```
backend/app/
├── games/
│   ├── __init__.py                 # Package initialization
│   ├── tic_tac_toe_engine.py      # Game logic & Minimax algorithm
│   ├── schemas.py                  # Pydantic request/response models
│   └── service.py                  # Game service & state management
├── api/
│   └── tictactoe.py               # FastAPI routes
└── main.py                         # Updated with tictactoe router
```

### Frontend Structure
```
frontend/src/
├── pages/
│   └── TicTacToePage.tsx           # Main game page
├── components/tictactoe/
│   ├── GameBoard.tsx               # 3x3 board UI
│   ├── GameInfo.tsx                # Status display
│   └── GameStats.tsx               # Statistics display
├── lib/
│   └── tictactoeAPI.ts            # API client
├── types/
│   └── tictactoe.ts               # TypeScript interfaces
└── App.tsx                         # Updated with routing
```

---

## 🚀 API Endpoints

All endpoints require authentication (JWT token).

### 1. **Start New Game**
```http
POST /api/games/tictactoe/new
Content-Type: application/json

{
  "difficulty": "hard"  // "easy", "medium", or "hard"
}

Response (200):
{
  "board": ["", "", "", "", "", "", "", "", ""],
  "board_2d": [["", "", ""], ["", "", ""], ["", "", ""]],
  "game_state": "in_progress",
  "winner": null,
  "move_count": 0,
  "difficulty": "hard"
}
```

### 2. **Get Game State**
```http
GET /api/games/tictactoe/{game_id}

Response (200):
{
  "board": ["X", "", "O", "", "", "", "", "", ""],
  "board_2d": [["X", "", "O"], ["", "", ""], ["", "", ""]],
  "game_state": "in_progress",
  "winner": null,
  "move_count": 2,
  "difficulty": "hard"
}
```

### 3. **Make Player Move**
```http
POST /api/games/tictactoe/{game_id}/move
Content-Type: application/json

{
  "position": 4  // 0-8: board position
}

Response (200):
{
  "success": true,
  "human_move_position": 4,
  "ai_move_position": 0,
  "game_state": {
    "board": ["O", "", "", "", "X", "", "", "", ""],
    "board_2d": [["O", "", ""], ["", "X", ""], ["", "", ""]],
    "game_state": "in_progress",
    "winner": null,
    "move_count": 2,
    "difficulty": "hard"
  },
  "message": "Human played at 4, AI played at 0"
}
```

### 4. **Reset Game**
```http
POST /api/games/tictactoe/{game_id}/reset

Response (200):
{
  "board": ["", "", "", "", "", "", "", "", ""],
  "board_2d": [["", "", ""], ["", "", ""], ["", "", ""]],
  "game_state": "in_progress",
  "winner": null,
  "move_count": 0,
  "difficulty": "hard"
}
```

### 5. **Get Game Statistics**
```http
GET /api/games/tictactoe/stats/summary

Response (200):
{
  "total_games": 10,
  "human_wins": 2,
  "ai_wins": 6,
  "draws": 2,
  "win_rate": 20.0
}
```

---

## 🤖 AI Algorithm: Minimax

### How It Works

The Minimax algorithm explores all possible game states to find the optimal move for the AI.

**Algorithm Steps:**
1. **Base Cases:**
   - If AI won: return high score (10 - depth) — prefers faster wins
   - If human won: return low score (depth - 10) — prefers slower losses
   - If board full: return 0 — neutral (draw)

2. **Recursive Cases:**
   - **Maximizing (AI's turn):** Find the maximum score among all possible moves
   - **Minimizing (Human's turn):** Find the minimum score among all possible moves

3. **Move Selection:**
   - Evaluate all available moves
   - Pick the move with the highest score

### Difficulty Levels

| Difficulty | Behavior | Winning Rate |
|------------|----------|--------------|
| **Easy** | 50% random, 50% best moves | ~10-20% |
| **Medium** | Prioritizes center (4) and corners (0,2,6,8) with 70% weight, some randomness | ~40-60% |
| **Hard** | Full Minimax algorithm, perfect play | ~95%+ (unbeatable if perfect) |

---

## 🎯 Game Rules

1. **Board Layout** (0-8):
   ```
   0 | 1 | 2
   ---------
   3 | 4 | 5
   ---------
   6 | 7 | 8
   ```

2. **Player**: Uses **X** (human)
3. **AI**: Uses **O**

4. **Winning Conditions:**
   - Three in a row (horizontal)
   - Three in a column (vertical)
   - Three on a diagonal

5. **Draw:** When all 9 cells are filled with no winner

---

## 🔧 Technical Implementation

### Backend Components

#### `TicTacToeEngine` (tic_tac_toe_engine.py)
Main game logic class:

```python
engine = TicTacToeEngine(difficulty="hard")
engine.make_move(4, Player.HUMAN)      # Player move at position 4
ai_move = engine.make_ai_move()        # AI generates move
state = engine.get_game_state()        # Get current state
engine.reset()                         # Reset game
```

**Key Methods:**
- `make_move(position, player)` - Make a move on the board
- `get_best_move()` - Get optimal move using Minimax
- `make_ai_move()` - Execute AI's move
- `check_winner()` - Check if there's a winner
- `get_game_state()` - Get current GameState enum
- `minimax(board, depth, is_maximizing)` - Minimax algorithm

#### `TicTacToeService` (service.py)
Game state management:

```python
service = TicTacToeService()
game_state = service.create_game(game_id, "hard")
response = service.make_player_move(game_id, position)
stats = service.get_stats()
```

**Key Methods:**
- `create_game(game_id, difficulty)` - Start new game
- `make_player_move(game_id, position)` - Process player move + AI response
- `get_game_state(game_id)` - Get current state
- `reset_game(game_id)` - Reset existing game
- `get_stats()` - Get game statistics

#### API Routes (tictactoe.py)
FastAPI endpoints with authentication:
- `POST /api/games/tictactoe/new` - Start game
- `GET /api/games/tictactoe/{game_id}` - Get state
- `POST /api/games/tictactoe/{game_id}/move` - Make move
- `POST /api/games/tictactoe/{game_id}/reset` - Reset
- `GET /api/games/tictactoe/stats/summary` - Get stats

### Frontend Components

#### `TicTacToePage` (pages/TicTacToePage.tsx)
Main container component:
- Game state management
- API integration
- Move handling
- Difficulty selection

#### `GameBoard` (components/tictactoe/GameBoard.tsx)
3x3 grid UI:
- Responsive design
- Disabled state during AI thinking
- Click handlers for moves
- Visual feedback

#### `GameInfo` (components/tictactoe/GameInfo.tsx)
Status display:
- Current game state
- Turn indicator
- AI thinking spinner
- Move counter
- Difficulty display

#### `GameStats` (components/tictactoe/GameStats.tsx)
Statistics display:
- Total games
- Win/loss/draw counts
- Win rate percentage

#### `tictactoeAPI` (lib/tictactoeAPI.ts)
API client:
- All backend endpoints
- Error handling
- Token management

---

## 🎮 User Workflow

### Game Flow

1. **Start Game:**
   - User selects difficulty
   - Frontend calls `POST /new` → backend creates game
   - Game initializes with empty board, state = "in_progress"

2. **Player Move:**
   - User clicks board cell
   - Frontend validates position (0-8, not occupied, game ongoing)
   - Calls `POST /{game_id}/move` with position
   - Backend executes:
     - Player move recorded
     - Checks if player won/drew
     - If game ongoing, AI generates move using Minimax
     - Returns updated state with both moves

3. **End Game:**
   - If AI/human won or draw, game_state changes
   - Statistics updated
   - UI shows winner/draw message
   - Player can reset or start new game

### UI Features

- **Responsive Design:** Works on mobile, tablet, desktop
- **Real-time Updates:** No page refresh
- **Move Validation:** Shows errors for invalid moves
- **AI Thinking Indicator:** Spinning loader during AI calculation
- **Statistics Tracking:** Persistent win/loss record
- **Smooth Animations:** Gradient backgrounds, hover effects

---

## 🧪 Testing

### Backend Testing

Test game logic:
```python
from app.games.tic_tac_toe_engine import TicTacToeEngine, Player

engine = TicTacToeEngine("hard")

# Test win condition
engine.make_move(0, Player.HUMAN)  # X
engine.make_move(3, Player.AI)     # O
engine.make_move(1, Player.HUMAN)  # X
engine.make_move(4, Player.AI)     # O
engine.make_move(2, Player.HUMAN)  # X - should win

assert engine.check_winner() == "X"
assert engine.get_game_state().value == "human_win"
```

### Frontend Testing

Test API calls:
```typescript
import { tictactoeAPI } from "@/lib/tictactoeAPI";

// Test game creation
const gameState = await tictactoeAPI.startNewGame("hard");
assert(gameState.game_state === "in_progress");

// Test move
const response = await tictactoeAPI.makeMove(gameId, 4);
assert(response.success === true);
```

---

## 📊 Performance Considerations

### Minimax Optimization

**Time Complexity:** O(9!) in worst case (~362,880 states)

**Optimizations:**
1. Depth parameter: Prefer faster wins (10 - depth scoring)
2. Early termination: Stop evaluating when winner found
3. Difficulty scaling: Easy/Medium modes reduce computation

### Memory Usage

- Game storage: In-memory dictionary (minimal)
- Board representation: 9-element list (27 bytes)
- Statistics: Simple counter object

---

## 🔐 Security

### Authentication
- All endpoints require JWT token
- Token passed via `Authorization: Bearer {token}` header
- Managed by existing auth system

### Validation
- Position validated (0-8 range)
- Cell occupancy checked
- Game state verification before moves
- Error handling for invalid operations

---

## 🚀 Deployment Checklist

- [x] Backend routes registered in main.py
- [x] Frontend page integrated in App.tsx
- [x] Navigation button added to ChatPage
- [x] Type safety verified (no TypeScript errors)
- [x] API client implemented
- [x] Error handling included
- [x] Responsive UI tested
- [x] Statistics tracking enabled

---

## 🎓 Key Features Summary

| Feature | Implementation |
|---------|-----------------|
| **Game Logic** | TicTacToeEngine with full rule validation |
| **AI Algorithm** | Minimax with difficulty scaling |
| **API Design** | RESTful with clear contracts |
| **Frontend UI** | React components with Tailwind CSS |
| **Type Safety** | Pydantic (backend) + TypeScript (frontend) |
| **State Management** | In-memory game storage per game_id |
| **Statistics** | Persistent tracking across sessions |
| **Error Handling** | Comprehensive validation & messages |
| **Accessibility** | Responsive design, clear status display |

---

## 📝 Usage Examples

### Quick Start

1. **Start Backend:**
   ```bash
   cd backend
   python -m uvicorn app.main:app --port 8000
   ```

2. **Start Frontend:**
   ```bash
   cd frontend
   npm run dev
   ```

3. **Play Game:**
   - Navigate to app at http://localhost:5173
   - Click "🎮 Tic Tac Toe" button in navigation
   - Select difficulty level
   - Click cells to play
   - Click "Reset Game" to play again

### API Usage (with Auth)

```bash
# Get token (from login)
TOKEN="your_jwt_token_here"

# Start new game
curl -X POST http://localhost:8000/api/games/tictactoe/new \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"difficulty": "hard"}'

# Make move at position 4 (center)
curl -X POST http://localhost:8000/api/games/tictactoe/game_123/move \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"position": 4}'
```

---

## 🔄 Future Enhancements

- **Multiplayer Mode:** Two human players competing
- **Move History:** Replay moves step-by-step
- **Difficulty Progression:** Auto-increase difficulty after wins
- **AI Variants:** Alpha-Beta pruning for faster computation
- **Leaderboard:** Global player statistics
- **Sound Effects:** Move sounds, win/loss notifications
- **Animations:** Smoother piece placement

---

## 📞 Support

For issues or questions:
1. Check error messages in browser console
2. Review API response details
3. Verify authentication token is valid
4. Ensure backend is running on correct port (8000)

---

**Version:** 1.0.0  
**Last Updated:** May 2026  
**Status:** ✅ Production Ready
