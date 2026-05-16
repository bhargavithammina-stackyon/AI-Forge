# Project-12 Quick Start Guide

## 🚀 Quick Setup (5 minutes)

### Step 1: Install MCP Dependencies

```bash
cd backend

# Install MCP packages
pip install mcp>=0.1.0 httpx>=0.24.0 feedparser>=6.0.10

# Or use requirements file:
pip install -r mcp_requirements.txt
```

### Step 2: Copy MCP Configuration

```bash
# Copy the MCP environment template
cp .env.mcp .env

# Or manually add to existing .env:
# MCP_SERVER_URL=http://127.0.0.1:3001
# MCP_SERVER_PORT=3001
```

### Step 3: Register MCP Router (One-time setup)

Edit `backend/app/main.py` and add:

```python
# At the top with other imports
from app.api import mcp

# After all existing app.include_router() calls
app.include_router(mcp.router)
```

### Step 4: Start MCP Server (Terminal 1)

```bash
cd backend
python -m uvicorn mcp_server.server:server --host 127.0.0.1 --port 3001 --reload
```

**Expected output:**
```
INFO:     Uvicorn running on http://127.0.0.1:3001
INFO:     Application startup complete
```

### Step 5: Start Backend (Terminal 2)

```bash
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### Step 6: Start Frontend (Terminal 3)

```bash
cd frontend
npm run dev
```

### Step 7: Test It!

Open your browser and:

1. Go to `http://127.0.0.1:5173` (frontend)
2. Login with your credentials
3. Navigate to Chat
4. Send message: **"Calculate 2 + 2"**
5. Watch the agent use the calculator tool automatically!

## 🛠 Verify Installation

### Check MCP Server Health

```bash
curl http://127.0.0.1:3001/health
```

Expected response: Tool descriptions and status

### Check Available Tools

```bash
curl http://127.0.0.1:8000/api/mcp/tools \
  -H "Authorization: Bearer <your_jwt_token>"
```

Expected response: List of 8 tools (calculator, web_search, file_reader, etc.)

### Test Calculator Tool

```bash
curl -X POST http://127.0.0.1:3001/execute \
  -H "Content-Type: application/json" \
  -d '{
    "tool": "calculator",
    "input": {"expression": "10 * 5 + 3"}
  }'
```

Expected response: `{"result": 53.0, "expression": "10 * 5 + 3"}`

## 📁 Project Structure

```
backend/
├── mcp_server/
│   ├── server.py                 ← MCP Server with tools
│   └── tools/
├── app/
│   ├── mcp/                      ← MCP Client & Registry
│   │   ├── client.py
│   │   ├── registry.py
│   │   ├── models.py
│   │   ├── config.py
│   │   └── __init__.py
│   ├── ai/
│   │   ├── mcp_agent.py          ← New agent with MCP
│   │   └── ...
│   ├── api/
│   │   ├── mcp.py                ← New MCP routes
│   │   └── ...
│   └── ...
└── .env.mcp
```

## 🎯 Example Conversations

### Example 1: Calculator

**User:** "What's the square root of 144?"

**Agent:**
1. Thinks: "This is a math question, I need the calculator"
2. Calls: `calculator(expression="sqrt(144)")`
3. MCP Server executes and returns: `12.0`
4. Responds: "The square root of 144 is 12"

### Example 2: Text Analysis

**User:** "Analyze this text: 'Hello world from AI agents'"

**Agent:**
1. Thinks: "This needs text analysis"
2. Calls: `text_analyzer(text="Hello world from AI agents")`
3. MCP Server returns: `{"word_count": 5, "character_count": 28, ...}`
4. Responds with statistics

### Example 3: JSON Parsing

**User:** "Is this valid JSON? {\"key\": \"value\"}"

**Agent:**
1. Thinks: "This needs JSON validation"
2. Calls: `json_parser(json_string=...)`
3. MCP Server parses and returns: `{"valid": true, "data": {...}}`
4. Responds: "Yes, this is valid JSON"

## 🔧 Common Commands

### Reload Tools (if you add new ones)

```bash
curl -X POST http://127.0.0.1:8000/api/mcp/tools/reload \
  -H "Authorization: Bearer <token>"
```

### Check MCP Agent Health

```bash
curl http://127.0.0.1:8000/api/mcp/health \
  -H "Authorization: Bearer <token>"
```

### View MCP Server Logs

```bash
# Check server output in Terminal 1
# Look for:
# - Tool registration messages
# - Tool execution logs
# - Performance timing
```

## ❌ Troubleshooting

### MCP Server won't start

```bash
# Check if port 3001 is in use
lsof -i :3001

# Kill the process
kill -9 <PID>

# Restart
python -m uvicorn mcp_server.server:server --port 3001
```

### Tools not loading

```bash
# Force tool reload
curl -X POST http://127.0.0.1:8000/api/mcp/tools/reload \
  -H "Authorization: Bearer <token>"

# Check logs for errors
```

### Agent not using tools

1. Check agent logs in backend terminal
2. Verify MCP server is running
3. Check tool health: `curl http://127.0.0.1:8000/api/mcp/health`

## 📊 Architecture Overview

```
User Input
    ↓
Frontend Chat Interface (unchanged)
    ↓
/api/mcp/chat endpoint
    ↓
MCPToolAgent (LangGraph)
    ├─ Think: "Do I need a tool?"
    ├─ Tool Use: Call MCP tool
    │   ├─ MCPClient makes HTTP request
    │   ├─ MCP Server executes tool
    │   └─ Returns result
    ├─ Reflect: Process result
    └─ Generate: Final response
    ↓
Stream back to Frontend (unchanged)
    ↓
User sees response + tool execution info
```

## 🎓 Key Concepts

### No Frontend Changes
- Same API contract: `/api/mcp/chat`
- Same streaming format
- Same authentication
- **Completely transparent to frontend**

### Dynamic Tool Loading
- Tools loaded from MCP server at startup
- New tools available immediately (no redeploy)
- Agent learns to use new tools automatically

### Type Safety
- All tool inputs validated
- Pydantic models for type checking
- Schema enforcement

### Streaming
- Intermediate steps streamed in real-time
- Tool execution visible to user
- Non-blocking I/O

## 📚 Next Steps

1. **Add Custom Tools**
   - Edit `mcp_server/server.py`
   - Add new `@server.call_tool()` function
   - Register in `register_tools()`
   - No frontend changes needed!

2. **Production Deployment**
   - Deploy MCP server separately
   - Use gunicorn for multiple workers
   - Add Redis for tool caching
   - Add monitoring/logging

3. **Performance Optimization**
   - Parallel tool execution
   - Tool result caching
   - Request batching

## 🐛 Debug Mode

Enable debug logging:

```python
# In backend/app/main.py
import logging
logging.basicConfig(level=logging.DEBUG)
```

This will show:
- Tool discovery process
- Tool execution calls
- MCP client communication
- Error details

## ✨ What's Unique About This Implementation

✅ **Agent logic unchanged**
✅ **Frontend unchanged** 
✅ **System prompts unchanged**
✅ **Streaming still works**
✅ **Authentication preserved**
✅ **Type-safe tool execution**
✅ **Easy to extend**
✅ **Production-ready**

---

**You now have a working AI agent with MCP tool integration!**

Need help? Check `PROJECT_12_MCP.md` for complete documentation.
