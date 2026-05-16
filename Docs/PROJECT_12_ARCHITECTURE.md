# Project-12 Architecture & Technical Design

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          FRONTEND (React + TypeScript)                       │
│                                                                              │
│  - Chat Interface (unchanged)                                               │
│  - Message Display (unchanged)                                              │
│  - Streaming Response Handler (unchanged)                                   │
│                                                                              │
│  API Endpoint: POST /api/mcp/chat (same format as before)                   │
└──────────────────────────────────┬──────────────────────────────────────────┘
                                   │
                                   │ HTTP Request: {"message": "..."}
                                   │ Response: Server-Sent Events (SSE)
                                   ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                     BACKEND MAIN APP (FastAPI + Python)                     │
│                                                                              │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │ API Layer (app/api/mcp.py)                                          │   │
│  │                                                                      │   │
│  │  • POST /api/mcp/chat              → Agent chat endpoint            │   │
│  │  • GET  /api/mcp/tools             → List available tools           │   │
│  │  • POST /api/mcp/tools/reload      → Reload tool registry           │   │
│  │  • GET  /api/mcp/health            → MCP health check               │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                   │                                          │
│                                   ▼                                          │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │ MCP Agent (app/ai/mcp_agent.py)                                    │   │
│  │                                                                      │   │
│  │  MCPToolAgent:                                                      │   │
│  │  ├─ initialize()        : Load tools from registry                  │   │
│  │  ├─ run()              : Execute agent workflow                     │   │
│  │  ├─ _think_node()      : LLM decides if tool needed               │   │
│  │  ├─ _use_tool_node()   : Execute tool via MCP Client              │   │
│  │  └─ _generate_response_node(): Create final answer                 │   │
│  │                                                                      │   │
│  │  LangGraph Workflow:                                                │   │
│  │  think → use_tool → {decide} ──→ use_tool (loop)                  │   │
│  │                  ├──────────────→ generate_response → END          │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                   │                                          │
│                                   ▼                                          │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │ MCP Integration Layer (app/mcp/)                                    │   │
│  │                                                                      │   │
│  │  ┌─────────────────────────────────────────────────────────────┐   │   │
│  │  │ MCPClient (client.py)                                       │   │   │
│  │  │                                                              │   │   │
│  │  │  • discover_tools()    : Get available tools from server    │   │   │
│  │  │  • execute_tool()      : Call tool via HTTP                 │   │   │
│  │  │  • get_tool()          : Get tool definition                │   │   │
│  │  │  • validate_tool_input(): Validate against schema           │   │   │
│  │  │                                                              │   │   │
│  │  │  Caching: 5-minute TTL on tool definitions                 │   │   │
│  │  │  Async: All operations non-blocking (httpx)                │   │   │
│  │  └─────────────────────────────────────────────────────────────┘   │   │
│  │                                │                                    │   │
│  │  ┌─────────────────────────────────────────────────────────────┐   │   │
│  │  │ ToolRegistry (registry.py)                                  │   │   │
│  │  │                                                              │   │   │
│  │  │  • initialize()        : Load tools on startup              │   │   │
│  │  │  • get_tool()          : Get by name                        │   │   │
│  │  │  • get_all_tools()     : Get all available tools            │   │   │
│  │  │  • has_tool()          : Check if tool exists               │   │   │
│  │  │  • get_tools_for_agent(): Format for LangGraph              │   │   │
│  │  └─────────────────────────────────────────────────────────────┘   │   │
│  │                                │                                    │   │
│  │  ┌─────────────────────────────────────────────────────────────┐   │   │
│  │  │ Data Models (models.py)                                     │   │   │
│  │  │                                                              │   │   │
│  │  │  • MCPTool         : Tool definition                         │   │   │
│  │  │  • ToolCall        : Tool invocation request                │   │   │
│  │  │  • ToolResult      : Tool execution result                 │   │   │
│  │  │  • AgentResponse   : Streaming response                     │   │   │
│  │  │  • MCPResponse     : MCP server response                    │   │   │
│  │  └─────────────────────────────────────────────────────────────┘   │   │
│  │                                                                      │   │
│  │  ┌─────────────────────────────────────────────────────────────┐   │   │
│  │  │ Configuration (config.py)                                   │   │   │
│  │  │                                                              │   │   │
│  │  │  • MCP_SERVER_URL      : http://127.0.0.1:3001             │   │   │
│  │  │  • TOOL_TIMEOUT        : 30s max per tool                  │   │   │
│  │  │  • MAX_TOOL_CALLS      : 10 max per request                │   │   │
│  │  │  • TOOL_CACHE_TTL      : 300s cache duration               │   │   │
│  │  └─────────────────────────────────────────────────────────────┘   │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                   │                                          │
│                                   │ HTTP POST to /execute                    │
│                                   │ Tool: calculator, Input: {expression}    │
│                                   ▼                                          │
└─────────────────────────────────────────────────────────────────────────────┘
                                   │
                                   │
                    ┌──────────────┴──────────────┐
                    │ Network (HTTP/1.1)           │
                    │ Base URL: 127.0.0.1:3001     │
                    └──────────────┬──────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    MCP SERVER (Standalone Service)                          │
│                    Port: 3001 (independent process)                         │
│                                                                              │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │ Tool Execution Engine (mcp_server/server.py)                        │   │
│  │                                                                      │   │
│  │  8 Available Tools:                                                 │   │
│  │                                                                      │   │
│  │  1. calculator(expression)                                          │   │
│  │     └─ Input:  "2 + sqrt(16)"                                       │   │
│  │     └─ Output: {result: 6.0}                                        │   │
│  │     └─ Time:   ~1ms                                                 │   │
│  │                                                                      │   │
│  │  2. web_search(query, num_results)                                  │   │
│  │     └─ Input:  "latest AI news", 5                                  │   │
│  │     └─ Output: [{title, url, snippet}, ...]                         │   │
│  │     └─ Time:   500ms - 2s (network)                                │   │
│  │                                                                      │   │
│  │  3. file_reader(file_path, max_lines)                               │   │
│  │     └─ Input:  "/tmp/data.txt", 100                                │   │
│  │     └─ Output: {content, truncated, total_lines}                   │   │
│  │     └─ Time:   50-500ms (file size)                                │   │
│  │                                                                      │   │
│  │  4. code_executor(language, code)                                   │   │
│  │     └─ Input:  "python", "print(2+2)"                              │   │
│  │     └─ Output: {stdout, stderr, returncode}                        │   │
│  │     └─ Time:   100ms - 5s (timeout: 10s)                           │   │
│  │                                                                      │   │
│  │  5. database_query(query, db_type)                                  │   │
│  │     └─ Input:  "SELECT * FROM users", "sqlite"                    │   │
│  │     └─ Output: {columns: [], rows: [], count}                      │   │
│  │     └─ Time:   50-500ms (query complexity)                         │   │
│  │                                                                      │   │
│  │  6. arxiv_search(query, max_results)                                │   │
│  │     └─ Input:  "machine learning", 5                               │   │
│  │     └─ Output: [{title, authors, arxiv_id, ...}, ...]             │   │
│  │     └─ Time:   1-3s (network dependent)                            │   │
│  │                                                                      │   │
│  │  7. json_parser(json_string)                                        │   │
│  │     └─ Input:  "{\"key\": \"value\"}"                               │   │
│  │     └─ Output: {valid, data, type} or {valid, error}              │   │
│  │     └─ Time:   <1ms                                                │   │
│  │                                                                      │   │
│  │  8. text_analyzer(text)                                             │   │
│  │     └─ Input:  "Hello world"                                       │   │
│  │     └─ Output: {word_count, character_count, unique_words, ...}   │   │
│  │     └─ Time:   <1ms                                                │   │
│  │                                                                      │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │ HTTP API (FastAPI)                                                  │   │
│  │                                                                      │   │
│  │  GET  /tools        → List all tool definitions                     │   │
│  │  POST /execute      → Execute tool                                  │   │
│  │  GET  /health       → Server health check                           │   │
│  │                                                                      │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Data Flow Example: User asks "Calculate 2 + 2"

```
1. FRONTEND
   ↓ User types: "Calculate 2 + 2" and clicks Send
   ├─ POST /api/mcp/chat
   └─ Body: {"message": "Calculate 2 + 2"}

2. API ENDPOINT (app/api/mcp.py)
   ↓ Receives request, validates JWT token
   ├─ get_mcp_agent()
   └─ agent.run("Calculate 2 + 2")

3. MCP AGENT (app/ai/mcp_agent.py)
   ├─ State: {messages: [], user_input: "Calculate 2 + 2"}
   │
   ├─ Node: think
   │  ├─ Get tools from registry
   │  └─ Call LLM: "What tools do you need?"
   │     LLM Response: "I need to use the calculator tool"
   │     Tool Call: {tool: "calculator", input: {expression: "2 + 2"}}
   │
   ├─ Node: use_tool (decided by _should_use_tool)
   │  ├─ Extract tool_call: calculator, {expression: "2 + 2"}
   │  └─ Call: mcp_client.execute_tool("calculator", {expression: "2 + 2"})
   │
4. MCP CLIENT (app/mcp/client.py)
   ├─ Validate input: ✓ {expression: "2 + 2"} matches schema
   └─ HTTP POST http://127.0.0.1:3001/execute
      Body: {"tool": "calculator", "input": {expression: "2 + 2"}}

5. MCP SERVER (mcp_server/server.py)
   ├─ Receive request
   ├─ Route to @calculator
   ├─ Execute: eval("2 + 2") = 4
   └─ HTTP Response: {result: 4, expression: "2 + 2"}

6. MCP CLIENT (receives response)
   ├─ Success: True
   ├─ ToolResult: {
   │    tool_name: "calculator",
   │    success: True,
   │    result: {result: 4, expression: "2 + 2"},
   │    execution_time_ms: 2.5
   │  }
   └─ Return to agent

7. MCP AGENT (receives tool result)
   ├─ Add ToolMessage to messages
   ├─ Check _should_use_tool()
   │  └─ No more tools needed
   │
   ├─ Node: generate_response
   │  ├─ Call LLM with all messages including tool result
   │  └─ LLM: "2 + 2 = 4"
   │
   └─ Return: {
        success: True,
        response: "The answer to 2 + 2 is 4",
        tool_calls: [{
          tool: "calculator",
          input: {expression: "2 + 2"},
          result: {result: 4},
          success: True
        }]
      }

8. API ENDPOINT
   ├─ Stream back via SSE
   ├─ Event 1: {type: "thought", content: "..."}
   ├─ Event 2: {type: "tool_use", tool_name: "calculator", ...}
   ├─ Event 3: {type: "tool_result", result: {...}}
   └─ Event 4: {type: "final_response", content: "The answer is 4"}

9. FRONTEND
   ├─ Receive SSE events
   ├─ Display thought
   ├─ Show tool execution: "📊 Using calculator..."
   ├─ Show result in real-time
   └─ Display final answer: "The answer to 2 + 2 is 4"
```

## State Machine: Agent Workflow

```
START
  │
  ├─→ [THINK NODE]
  │   ├─ Input: User message + chat history
  │   ├─ Process: Call LLM with tool descriptions
  │   ├─ Decision: Tool needed? Yes/No
  │   └─ Output: AIMessage with tool_call (or regular response)
  │
  ├─→ [SHOULD_USE_TOOL?]
  │   ├─ If tool_calls present AND step_count < max_iterations
  │   │  └─→ YES, go to USE_TOOL
  │   │
  │   └─ Else
  │      └─→ NO, go to GENERATE_RESPONSE
  │
  ├─→ [USE_TOOL NODE] (if needed)
  │   ├─ Input: tool_call from LLM
  │   ├─ Process:
  │   │  ├─ Validate input against schema
  │   │  ├─ Call MCP Client
  │   │  ├─ MCP Client calls MCP Server
  │   │  ├─ Wait for result
  │   │  └─ Handle success/error
  │   ├─ Output: ToolMessage with result
  │   └─ Loop: Back to SHOULD_USE_TOOL?
  │
  ├─→ [GENERATE_RESPONSE NODE]
  │   ├─ Input: Full message history + tool results
  │   ├─ Process: Call LLM for final answer
  │   └─ Output: Final response text
  │
  └─→ END
```

## Type Safety Flow

```
User Input (string)
  │
  ├─ Pydantic: ChatRequest
  │  └─ message: str ✓
  │
  ├─ Agent Processing
  │  ├─ AgentState (Pydantic)
  │  │  ├─ messages: List[BaseMessage]
  │  │  ├─ user_input: str
  │  │  ├─ tool_calls: List[Dict]
  │  │  └─ ...
  │  │
  │  ├─ Tool Execution
  │  │  ├─ MCPTool (Pydantic)
  │  │  │  ├─ name: str
  │  │  │  ├─ description: str
  │  │  │  └─ inputSchema: ToolInputSchema
  │  │  │
  │  │  ├─ ToolCall (Pydantic)
  │  │  │  ├─ tool_name: str
  │  │  │  └─ tool_input: Dict
  │  │  │
  │  │  └─ ToolResult (Pydantic)
  │  │     ├─ tool_name: str
  │  │     ├─ success: bool
  │  │     ├─ result: Union[str, Dict]
  │  │     ├─ error: Optional[str]
  │  │     └─ execution_time_ms: float
  │  │
  │  └─ AgentResponse (Pydantic)
  │     ├─ type: str (thought|tool_use|tool_result|final_answer|error)
  │     ├─ content: Union[str, Dict]
  │     ├─ tool_name: Optional[str]
  │     └─ ...
  │
  └─ Response (JSON-serializable via Pydantic)
     └─ Streamed as SSE events
```

## Concurrency Model

```
Request Handling (FastAPI async)
  │
  ├─ Endpoint: async def chat_with_mcp_agent(request)
  │  │
  │  ├─ get_mcp_agent() → Global singleton
  │  │  └─ Initialized once, reused for all requests
  │  │
  │  ├─ agent.run(message) → async
  │  │  │
  │  │  ├─ think_node() → asyncio.to_thread(llm.invoke)
  │  │  │  └─ Runs LLM in thread pool (non-blocking)
  │  │  │
  │  │  └─ use_tool_node() → async
  │  │     │
  │  │     └─ mcp_client.execute_tool() → async (httpx)
  │  │        └─ Non-blocking HTTP request
  │  │           └─ Wait for MCP server response
  │  │
  │  └─ yield response events → SSE streaming
  │     └─ Events sent as they're generated
  │
  └─ Multiple concurrent requests
     └─ Each gets own agent instance (or thread-safe singleton)
        └─ Async operations interleave efficiently
```

## Security Layers

```
Request
  │
  ├─ Layer 1: Authentication
  │  └─ JWT token validation via get_current_user()
  │     └─ No token = 401 Unauthorized
  │
  ├─ Layer 2: Input Validation
  │  └─ Pydantic model validation
  │     ├─ ChatRequest validation
  │     └─ Tool input schema validation
  │
  ├─ Layer 3: Tool Execution Safety
  │  │
  │  ├─ Calculator
  │  │  └─ Regex validation: only safe characters
  │  │
  │  ├─ Code Executor
  │  │  ├─ Timeout: 10 seconds max
  │  │  ├─ Subprocess: isolated from main process
  │  │  └─ No shell expansion
  │  │
  │  ├─ File Reader
  │  │  ├─ Path whitelist: only allowed directories
  │  │  └─ Resolved path check: prevent path traversal
  │  │
  │  └─ Database Query
  │     └─ SQL whitelist: SELECT only (no INSERT/UPDATE/DELETE)
  │
  └─ Layer 4: Rate Limiting (optional)
     └─ Max 10 tool calls per request
        └─ Max 30-second timeout per request
```

## Error Handling Flow

```
Tool Execution Request
  │
  ├─ Try to Execute
  │  │
  │  ├─ Network Error
  │  │  └─ MCP Client catches httpx.ConnectError
  │  │     └─ Returns ToolResult with success=False, error="Connection failed"
  │  │     └─ Agent decides: retry or skip tool
  │  │
  │  ├─ Validation Error
  │  │  └─ Invalid input against schema
  │  │     └─ Caught by validate_tool_input()
  │  │     └─ Agent receives error message
  │  │
  │  ├─ Tool Execution Error
  │  │  └─ Tool throws exception
  │  │     └─ MCP Server catches and returns error response
  │  │     └─ Agent uses error message to retry or skip
  │  │
  │  └─ Timeout Error
  │     └─ Tool takes > 30 seconds
  │        └─ HTTP client timeout
  │           └─ Caught, returned as error
  │
  └─ Agent Response Options
     ├─ Retry with different tool
     ├─ Use cached result if available
     ├─ Generate response without tool
     └─ Return error to user
```

## Performance Characteristics

```
Tool Execution Times (typical)
│
├─ Calculator:         <1ms (immediate evaluation)
├─ JSON Parser:        <1ms (parsing)
├─ Text Analyzer:      <1ms (string operations)
├─ File Reader:        50-500ms (disk I/O + file size)
├─ Database Query:     50-500ms (query complexity)
├─ Web Search:         500ms - 2s (network latency)
├─ ArXiv Search:       1-3s (network latency + parsing)
└─ Code Executor:      100ms - 5s (code complexity + language)

Total Request Time (user asks "calculate 2+2")
│
├─ Agent think:        500-2000ms (LLM call)
├─ Tool execute:       <10ms (calculator)
├─ Agent response:     500-2000ms (LLM call)
├─ Streaming overhead: ~50ms
│
└─ Total:              ~1-4 seconds
   └─ Perceived as instant with streaming
```

## Scalability Considerations

```
Current Single-Server Architecture:
│
├─ MCP Server (Port 3001)
│  └─ Single process
│     └─ Max ~100 concurrent tool calls
│        └─ Each tool is sequential
│
├─ Backend (Port 8000)
│  └─ Uvicorn with multiple workers
│     └─ Each worker has MCP client
│        └─ Concurrent agent instances
│
└─ Frontend (Port 5173)
   └─ Independent React app

Scalability Improvements:
│
├─ Horizontal Scaling
│  ├─ Multiple MCP servers (behind load balancer)
│  ├─ Multiple backend instances
│  └─ Message queue for tool requests
│
├─ Caching
│  ├─ Cache tool definitions (5min TTL)
│  ├─ Cache frequent tool results
│  └─ Redis for distributed cache
│
├─ Async Optimization
│  ├─ Run multiple tools in parallel
│  ├─ Batch tool requests
│  └─ Connection pooling
│
└─ Monitoring
   ├─ Track tool execution times
   ├─ Monitor error rates
   └─ Alert on MCP server downtime
```

---

This architecture ensures clean separation of concerns while maintaining transparency to the frontend and agent logic.
