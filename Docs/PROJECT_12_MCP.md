# Project-12: Full-Stack AI Agent with MCP Integration

## Overview

Project-12 demonstrates a complete implementation of an AI agent application that uses **Model Context Protocol (MCP)** for dynamic tool execution. The key architectural principle is that the agent workflow, frontend UI, and system prompts remain completely unchanged while the tool execution layer switches from hardcoded functions to MCP-provided tools.

## Architecture

### Core Components

```
AI_Forge/
├── backend/
│   ├── app/
│   │   ├── mcp/                    # MCP integration
│   │   │   ├── __init__.py
│   │   │   ├── client.py           # MCP client (communicates with MCP server)
│   │   │   ├── registry.py         # Tool registry (manages available tools)
│   │   │   ├── models.py           # Data models and types
│   │   │   └── config.py           # MCP configuration
│   │   ├── ai/
│   │   │   ├── mcp_agent.py       # Agent with MCP tool support
│   │   │   ├── llm.py             # LLM initialization (unchanged)
│   │   │   └── ...                 # Existing AI modules
│   │   ├── api/
│   │   │   ├── mcp.py             # MCP agent routes
│   │   │   └── ...                 # Existing routes (unchanged)
│   │   └── ...
│   ├── mcp_server/
│   │   ├── server.py              # MCP server with tool implementations
│   │   └── tools/
│   │       ├── __init__.py
│   │       ├── web_search.py
│   │       ├── calculator.py
│   │       ├── file_reader.py
│   │       ├── code_executor.py
│   │       ├── database_query.py
│   │       ├── arxiv_search.py
│   │       ├── json_parser.py
│   │       └── text_analyzer.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   └── MCPChat.tsx        # MCP chat interface (can be reused)
│   │   └── ...                     # All other components unchanged
│   └── ...
└── Docs/
    └── PROJECT_12_MCP.md
```

## Key Features

### 1. **MCP Server** (`backend/mcp_server/server.py`)
- Standalone Python server running on port 3001
- Implements 8+ tools dynamically
- Each tool exposes an OpenAPI-compatible interface
- Tools are registered with schemas and validation

### 2. **MCP Client** (`backend/app/mcp/client.py`)
- HTTP-based communication with MCP server
- Async/await for non-blocking execution
- Tool discovery and caching
- Error handling and retries
- Execution time tracking

### 3. **Tool Registry** (`backend/app/mcp/registry.py`)
- Central registry for available tools
- Lazy loading of tool definitions
- Tool filtering and querying
- Schema validation

### 4. **MCP Agent** (`backend/app/ai/mcp_agent.py`)
- LangGraph-based orchestration
- Unchanged agent logic
- Dynamic tool binding
- Streaming intermediate steps
- Error handling

### 5. **API Routes** (`backend/app/api/mcp.py`)
- Chat endpoint with streaming
- Tools list endpoint
- Tool reload endpoint
- Health check endpoint

## Supported MCP Tools

### 1. **Web Search** (`web_search`)
```python
Input: {query: str, num_results: int}
Output: [{title, url, snippet}]
```

### 2. **Calculator** (`calculator`)
```python
Input: {expression: str}
Output: {result: float, expression: str}
Supports: Math functions, operators, advanced calculations
```

### 3. **File Reader** (`file_reader`)
```python
Input: {file_path: str, max_lines: int}
Output: {content: str, truncated: bool, total_lines: int}
```

### 4. **Code Executor** (`code_executor`)
```python
Input: {language: str, code: str}
Output: {stdout: str, stderr: str, returncode: int}
Supports: python, javascript, bash
```

### 5. **Database Query** (`database_query`)
```python
Input: {query: str, db_type: str}
Output: {columns: [], rows: [], count: int}
Note: SELECT queries only
```

### 6. **ArXiv Search** (`arxiv_search`)
```python
Input: {query: str, max_results: int}
Output: [{title, authors, published, summary, arxiv_id}]
```

### 7. **JSON Parser** (`json_parser`)
```python
Input: {json_string: str}
Output: {valid: bool, data: any, type: str} or {valid: false, error, line, column}
```

### 8. **Text Analyzer** (`text_analyzer`)
```python
Input: {text: str}
Output: {word_count, character_count, unique_words, avg_word_length, line_count}
```

## Workflow

### Request Flow

```
User Input
    ↓
Frontend (No Changes)
    ↓
API Endpoint: /api/mcp/chat
    ↓
MCP Agent (LangGraph)
    ├─→ Think Node: "Do I need a tool?"
    ├─→ Tool Use Node: "Call tool via MCP Client"
    ├─→ MCP Client: Make HTTP request to MCP Server
    ├─→ MCP Server: Execute tool (web_search, calculator, etc.)
    ├─→ Tool Result: Return to agent
    ├─→ Loop back if more tools needed (max 10 iterations)
    ├─→ Generate Response Node: Create final answer
    └─→ Stream back to Frontend
    ↓
Frontend receives SSE stream
    ↓
User sees response with tool execution logs
```

### Agent Decision Logic

The agent follows this unchanged workflow:

1. **Receive** user input
2. **Think** - Analyze query, decide if tool needed
3. **Tool Use** - Call appropriate tool via MCP
4. **Reflect** - Integrate tool result
5. **Loop/Exit** - Continue or generate final response
6. **Stream** - Send results to frontend in real-time

## Setup and Installation

### 1. **Prerequisites**

```bash
# Ensure Python 3.10+
python --version

# Ensure pip is updated
pip install --upgrade pip
```

### 2. **Backend Setup**

```bash
# Navigate to backend directory
cd backend

# Create .env file with MCP settings
echo "MCP_SERVER_URL=http://127.0.0.1:3001" >> .env
echo "MCP_SERVER_PORT=3001" >> .env
echo "TOOL_TIMEOUT_SECONDS=30" >> .env
echo "MAX_TOOL_CALLS_PER_REQUEST=10" >> .env
```

### 3. **Install MCP Dependencies**

```bash
# Add to requirements.txt:
# mcp>=0.1.0
# httpx>=0.24.0
# feedparser>=6.0.10

pip install -r requirements.txt
```

### 4. **Start MCP Server** (Terminal 1)

```bash
# From backend directory
cd mcp_server
python -m uvicorn server:server --host 127.0.0.1 --port 3001 --reload
```

### 5. **Start Backend** (Terminal 2)

```bash
# From backend directory (modified main.py to register MCP router)
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 6. **Update Main App** (if not already done)

In `backend/app/main.py`, register the MCP router:

```python
from app.api import mcp

# ... existing code ...

app.include_router(mcp.router)
```

### 7. **Start Frontend** (Terminal 3)

```bash
cd frontend
npm run dev
```

### 8. **Verify Setup**

```bash
# Check MCP server health
curl http://127.0.0.1:3001/health

# List available tools
curl http://127.0.0.1:8000/api/mcp/tools \
  -H "Authorization: Bearer <your_token>"

# Check MCP agent health
curl http://127.0.0.1:8000/api/mcp/health \
  -H "Authorization: Bearer <your_token>"
```

## Configuration

### Environment Variables (.env)

```bash
# MCP Server
MCP_SERVER_URL=http://127.0.0.1:3001
MCP_SERVER_PORT=3001
MCP_SERVER_HOST=127.0.0.1

# Tool Settings
ENABLE_WEB_SEARCH=true
ENABLE_CODE_EXECUTOR=true
ENABLE_DATABASE_QUERY=false
ENABLE_FILE_READER=false

# Execution Settings
TOOL_TIMEOUT_SECONDS=30
MAX_TOOL_CALLS_PER_REQUEST=10

# Security
FILE_READ_DIR=/tmp
DATABASE_PATH=:memory:

# Cache
TOOL_CACHE_TTL_SECONDS=300
```

## API Endpoints

### 1. **Chat with MCP Agent**

**Endpoint:** `POST /api/mcp/chat`

**Authentication:** Required (JWT token)

**Request:**
```json
{
  "message": "What is 2 + 2?"
}
```

**Response (Streaming SSE):**
```
data: {"type": "thought", "content": "User asked..."}
data: {"type": "tool_use", "tool_name": "calculator", "input": {...}}
data: {"type": "tool_result", "result": {...}}
data: {"type": "final_response", "content": {...}}
```

### 2. **List Available Tools**

**Endpoint:** `GET /api/mcp/tools`

**Authentication:** Required (JWT token)

**Response:**
```json
{
  "tools": [
    {
      "name": "calculator",
      "description": "Perform mathematical calculations",
      "schema": {...}
    }
  ],
  "total": 8
}
```

### 3. **Reload Tools**

**Endpoint:** `POST /api/mcp/tools/reload`

**Authentication:** Required (JWT token)

**Response:**
```json
{
  "success": true,
  "tools_loaded": 8,
  "tool_names": ["calculator", "web_search", ...]
}
```

### 4. **Health Check**

**Endpoint:** `GET /api/mcp/health`

**Response:**
```json
{
  "status": "healthy",
  "mcp_server_url": "http://127.0.0.1:3001",
  "tools_available": 8
}
```

## Frontend Integration

### No Changes Required!

The frontend remains completely unchanged. The existing chat interface automatically works with MCP tools:

```typescript
// frontend/src/components/chat/ChatInput.tsx
// No modifications needed - same API contract
const response = await fetch("/api/mcp/chat", {
  method: "POST",
  body: JSON.stringify({ message }),
  // ... existing code
});
```

The streaming response handling remains the same because MCP tools stream responses in the same format as hardcoded tools.

## Type Safety

All MCP interactions are fully typed with Pydantic models:

```python
from app.mcp import MCPTool, ToolCall, ToolResult, AgentResponse

# Type-safe tool execution
result: ToolResult = await mcp_client.execute_tool(
    tool_name="calculator",
    tool_input={"expression": "2 + 2"},
)
```

## Error Handling

### Tool Execution Errors

```python
if not result.success:
    logger.error(f"Tool failed: {result.error}")
    # Agent handles gracefully and retries or uses alternative approach
```

### MCP Server Unavailable

```python
# If MCP server is down:
# 1. Client catches connection error
# 2. Falls back to cached tools
# 3. Returns error response to frontend
# 4. Frontend shows user-friendly message
```

### Tool Validation Errors

```python
# Invalid input parameters
is_valid, error = await mcp_client.validate_tool_input(
    tool_name="calculator",
    tool_input={"invalid": "input"}
)
if not is_valid:
    logger.error(f"Validation error: {error}")
```

## Extending MCP

### Add a New Tool

1. **Implement in MCP Server:**

```python
# backend/mcp_server/server.py

@server.call_tool()
async def my_new_tool(param1: str, param2: int) -> str:
    """Description of tool"""
    # Implementation
    return json.dumps({"result": "..."})
```

2. **Register in Tool Registry:**

```python
# In register_tools() function
Tool(
    name="my_new_tool",
    description="My new tool",
    inputSchema={...}
)
```

3. **No Frontend Changes Needed!**
   - Tool automatically available in agent
   - Agent learns to use it dynamically
   - Existing chat interface works as-is

## Performance Considerations

### Tool Execution Times

- **Calculator:** <10ms
- **Web Search:** 500ms - 2s (network dependent)
- **File Reader:** 50-500ms (file size dependent)
- **Code Executor:** 100ms - 5s (code complexity dependent)
- **Database Query:** 50-500ms (query complexity dependent)
- **ArXiv Search:** 1-3s (network dependent)

### Optimization Strategies

1. **Tool Caching:** Tool definitions cached for 5 minutes
2. **Parallel Execution:** Multiple tool calls can run in parallel
3. **Streaming:** Intermediate results streamed to frontend immediately
4. **Async First:** All I/O operations are non-blocking

## Security Features

### Input Validation

- All tool inputs validated against schema
- Expression validation in calculator
- File path whitelist in file reader
- SQL injection prevention in database tool

### Sandboxing

- Code executor runs in subprocess with timeout
- No access to system files
- Limited environment variables
- Configurable execution timeout

### Authentication

- All endpoints require JWT token
- Token validation before tool execution
- Audit logging for tool calls

## Monitoring and Logging

### Execution Logging

```python
logger.info(f"Tool 'calculator' executed successfully in {execution_time:.2f}ms")
logger.error(f"Tool execution failed: {error}")
```

### Metrics

- Tool execution time
- Success/failure rate
- Tool usage frequency
- Error types and messages

## Troubleshooting

### MCP Server Won't Start

```bash
# Check if port 3001 is in use
lsof -i :3001

# Kill existing process
kill -9 <PID>

# Restart server
python -m uvicorn server:server --port 3001
```

### Tools Not Discovered

```bash
# Manually trigger discovery
curl http://127.0.0.1:8000/api/mcp/tools/reload \
  -X POST \
  -H "Authorization: Bearer <token>"
```

### Tool Execution Timeout

```bash
# Increase timeout in .env
TOOL_TIMEOUT_SECONDS=60
```

## Testing

### Test MCP Server

```bash
# Test web search tool
curl -X POST http://127.0.0.1:3001/execute \
  -H "Content-Type: application/json" \
  -d '{
    "tool": "calculator",
    "input": {"expression": "2 + 2"}
  }'
```

### Test Agent

```bash
# Test agent with calculator
curl -X POST http://127.0.0.1:8000/api/mcp/chat \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"message": "What is 2 + 2?"}'
```

## Production Deployment

### 1. **MCP Server**
- Deploy as separate microservice
- Use gunicorn/uvicorn with multiple workers
- Add reverse proxy (nginx)
- Configure TLS

### 2. **Backend**
- Include MCP client in main app
- Add health checks for MCP server
- Implement circuit breaker pattern
- Add fallback tools

### 3. **Frontend**
- No changes needed!
- Existing deployment works as-is
- No new environment variables

## Key Principles

### ✅ **What Stays the Same**

1. Agent workflow logic
2. Frontend UI and components
3. System prompts
4. User interaction flow
5. API contracts
6. Authentication

### ✅ **What Changes**

1. Tool execution layer (local → MCP)
2. Tool registration (hardcoded → dynamic)
3. Backend dependencies (add MCP client)
4. Configuration (add MCP settings)

### ✅ **Benefits**

- **Scalability:** Add tools without redeploying agent
- **Modularity:** Tools in separate server
- **Flexibility:** Swap tools at runtime
- **Maintainability:** Clear separation of concerns
- **Reusability:** Tools can be used by other agents
- **Zero Frontend Changes:** Complete backend transparency

## Example: Adding Calculator to Your Chat

```typescript
// Frontend (UNCHANGED)
const response = await fetch("/api/mcp/chat", {
  method: "POST",
  body: JSON.stringify({ message: "Calculate 123 * 456" })
});
```

```python
# Backend (AUTOMATIC)
# 1. Agent receives "Calculate 123 * 456"
# 2. Agent thinks: "I need the calculator tool"
# 3. Agent calls: calculator(expression="123 * 456")
# 4. MCP Client makes HTTP request to MCP Server
# 5. MCP Server executes: eval("123 * 456")
# 6. Returns: {"result": 56088}
# 7. Agent generates: "123 × 456 = 56,088"
# 8. Streams back to frontend
```

**No code changes to frontend or system prompts!**

## References

- [Model Context Protocol](https://modelcontextprotocol.io/)
- [LangGraph Documentation](https://langchain-ai.github.io/langgraph/)
- [FastAPI Streaming](https://fastapi.tiangolo.com/advanced/streaming-responses/)
- [Pydantic Documentation](https://docs.pydantic.dev/)

## Support

For issues or questions:

1. Check logs: `backend/logs/mcp_agent.log`
2. Verify MCP server: `curl http://127.0.0.1:3001/health`
3. Test tools: `curl -X POST http://127.0.0.1:3001/execute`
4. Check configuration: Verify all env vars in `.env`

---

**Project-12 demonstrates that modern AI applications can be built with pluggable tool systems that maintain clean separation of concerns while keeping the user experience seamless.**
