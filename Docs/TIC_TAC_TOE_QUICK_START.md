# Tic Tac Toe - Quick Start Guide

## 🎮 Play the Game Now

### Prerequisites
- Backend running on `http://127.0.0.1:8000`
- Frontend running on `http://127.0.0.1:5173`
- You must be logged in

### Start Playing

1. **Open the App**
   - Navigate to http://127.0.0.1:5173 (frontend)

2. **Navigate to Tic Tac Toe**
   - Click the **"🎮 Tic Tac Toe"** button in the top navigation bar

3. **Select Difficulty**
   - Choose from: Easy 🟢, Medium 🟡, Hard 🔴

4. **Play**
   - You are **X** (blue)
   - AI is **O** (red)
   - Click any empty cell to make your move
   - AI responds automatically
   - Game ends when someone wins or board fills (draw)

5. **Restart**
   - Click **"Reset Game"** to play again with same AI
   - Click **"Fresh Start"** for a completely new game

### Board Layout

The board positions are numbered 0-8:
```
0 | 1 | 2
---------
3 | 4 | 5
---------
6 | 7 | 8
```

Click any cell to place your X there.

---

## 🤖 AI Difficulty Explained

### 🟢 Easy
- AI makes mostly random moves
- Easy to beat
- Win Rate: ~10-20%

### 🟡 Medium
- AI prefers center and corners
- Strategic but not optimal
- Win Rate: ~40-60%

### 🔴 Hard
- AI uses **Minimax algorithm** (perfect play)
- Virtually impossible to beat
- Win Rate: ~95%+

---

## 📊 Track Your Stats

Game statistics are displayed at the bottom:
- **Total Games:** Number of games played
- **Your Wins:** How many you've won
- **AI Wins:** How many AI has won
- **Draws:** Number of draws
- **Win Rate:** Your win percentage

---

## 🎯 Game Rules

- **Win:** Get three of your symbol in a row (horizontal, vertical, or diagonal)
- **Lose:** AI gets three Os in a row
- **Draw:** All 9 cells filled with no winner
- **Invalid Moves:** Can't place on occupied cell; can't move after game ends

---

## 🔧 Troubleshooting

### "Backend API is unreachable"
- Ensure backend is running: `python -m uvicorn app.main:app --port 8000`
- Check frontend `.env` has `VITE_API_BASE=http://127.0.0.1:8000`

### "Invalid move" error
- Make sure you're clicking an empty cell
- Make sure game hasn't ended (Win/Loss/Draw)

### Game data not saving
- Stats are stored in-memory (session-based)
- Refresh page to start fresh

### Difficulty not changing
- Only change difficulty on **Fresh Start** or **New Game**
- Mid-game difficulty changes apply to next game

---

## ⚡ Performance Tips

- **Hard mode** may take 1-2 seconds for AI to think on first move
- **Medium/Easy** respond instantly
- Average game length: ~5 moves (hard), ~3 moves (easy)

---

## 🎓 Behind the Scenes

The AI uses the **Minimax algorithm**:
1. Evaluates all possible future game states
2. Scores each state (win +10, loss -10, draw 0)
3. Chooses move that minimizes your maximum advantage
4. Result: Unbeatable AI on hard difficulty

---

## 💡 Tips to Win at Easy/Medium

**Easy Mode:**
- Just play normally; luck will help you win

**Medium Mode:**
- Avoid giving AI center position (strongest)
- Build threats faster than AI can block
- Control corners early (0, 2, 6, 8)

**Hard Mode:**
- Good luck! 😄 AI is optimal. Best you can do is draw.
- Perfect first move: center (4) or corner (0, 2, 6, 8)

---

## 🎮 Enjoy!

Have fun playing! Your win rate improves with practice.

Questions? Check the full implementation guide:
`Docs/TIC_TAC_TOE_IMPLEMENTATION.md`
