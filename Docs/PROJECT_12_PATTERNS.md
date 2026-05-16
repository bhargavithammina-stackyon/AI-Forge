# Project-12 Integration Patterns & Examples

## Pattern 1: Adding a New MCP Tool

### Step 1: Implement Tool in MCP Server

```python
# File: backend/mcp_server/server.py

@server.call_tool()
async def weather(location: str, unit: str = "celsius") -> str:
    """
    Get weather information for a location
    """
    try:
        import requests
        
        response = requests.get(
            f"https://api.weather.gov/points/{location}",
            timeout=5
        )
        data = response.json()
        
        return json.dumps({
            "location": location,
            "temperature": data.get("temperature"),
            "condition": data.get("shortForecast"),
            "unit": unit
        })
    except Exception as e:
        return json.dumps({"error": str(e)})
```

### Step 2: Register Tool

```python
# Still in backend/mcp_server/server.py
# In register_tools() function

Tool(
    name="weather",
    description="Get weather information for a location",
    inputSchema={
        "type": "object",
        "properties": {
            "location": {
                "type": "string",
                "description": "City name or coordinates"
            },
            "unit": {
                "type": "string",
                "description": "Temperature unit (celsius or fahrenheit)",
                "enum": ["celsius", "fahrenheit"],
                "default": "celsius"
            }
        },
        "required": ["location"]
    }
)
```

### Step 3: Verify Tool Works

```bash
# Test the tool directly
curl -X POST http://127.0.0.1:3001/execute \
  -H "Content-Type: application/json" \
  -d '{
    "tool": "weather",
    "input": {"location": "New York", "unit": "fahrenheit"}
  }'
```

### Step 4: Tool Automatically Available in Agent!

```bash
# Frontend user types: "What's the weather in Paris?"
# No frontend changes needed!
# No system prompt changes needed!
# Agent automatically uses the weather tool
```

## Pattern 2: Tool with Complex Logic

### Example: Database Schema Explorer

```python
# backend/mcp_server/server.py

@server.call_tool()
async def db_schema_explorer(database: str, table: str = None) -> str:
    """
    Explore database schema
    """
    try:
        import sqlite3
        
        conn = sqlite3.connect(database)
        cursor = conn.cursor()
        
        if table:
            # Get specific table schema
            cursor.execute(f"PRAGMA table_info({table})")
            columns = cursor.fetchall()
            
            schema = {
                "table": table,
                "columns": [
                    {
                        "name": col[1],
                        "type": col[2],
                        "nullable": col[3] == 0
                    }
                    for col in columns
                ]
            }
        else:
            # Get all tables
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            schema = {"tables": tables}
        
        conn.close()
        return json.dumps(schema)
        
    except Exception as e:
        return json.dumps({"error": str(e)})
```

### Register:

```python
Tool(
    name="db_schema_explorer",
    description="Explore database structure and schema",
    inputSchema={
        "type": "object",
        "properties": {
            "database": {"type": "string", "description": "Database path"},
            "table": {"type": "string", "description": "Specific table (optional)"}
        },
        "required": ["database"]
    }
)
```

## Pattern 3: Tool with Streaming Data

### Example: Real-time Data Fetcher

```python
# backend/mcp_server/server.py

@server.call_tool()
async def stock_price(symbol: str) -> str:
    """
    Get real-time stock price
    Connects to financial API
    """
    try:
        import aiohttp
        
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"https://api.example.com/stock/{symbol}",
                timeout=5
            ) as resp:
                data = await resp.json()
                
                return json.dumps({
                    "symbol": symbol,
                    "price": data["price"],
                    "change": data["change"],
                    "timestamp": data["timestamp"]
                })
    except Exception as e:
        return json.dumps({"error": str(e)})
```

## Pattern 4: Tool with Validation

### Example: Email Validator

```python
# backend/mcp_server/server.py

@server.call_tool()
async def validate_email(email: str) -> str:
    """
    Validate email address format and check deliverability
    """
    try:
        import re
        from email_validator import validate_email as vv
        
        # Basic regex check
        if not re.match(r"^[^@]+@[^@]+\.[^@]+$", email):
            return json.dumps({
                "valid": False,
                "reason": "Invalid format"
            })
        
        # Deep validation
        try:
            valid_email = vv(email)
            return json.dumps({
                "valid": True,
                "normalized": valid_email.email
            })
        except Exception as e:
            return json.dumps({
                "valid": False,
                "reason": str(e)
            })
            
    except Exception as e:
        return json.dumps({"error": str(e)})
```

## Pattern 5: Chaining Multiple Tools

### User Request: "Create a report of stock prices and save to CSV"

```python
# Agent automatically chains:

# Step 1: Get stock prices
stock_price(symbol="AAPL")  → $150.25
stock_price(symbol="GOOGL") → $2845.30
stock_price(symbol="MSFT")  → $380.15

# Step 2: Generate CSV
json_parser(json_string='...')  → Validates format

# Step 3: Write to file  
code_executor(
    language="python",
    code="""
import csv
with open('stocks.csv', 'w') as f:
    writer = csv.writer(f)
    writer.writerow(['Symbol', 'Price'])
    writer.writerow(['AAPL', 150.25])
    writer.writerow(['GOOGL', 2845.30])
"""
)

# No prompt engineering needed!
# No explicit tool orchestration in code!
# Agent figures it out automatically!
```

## Pattern 6: Error Recovery

### Tool Call Fails → Automatic Recovery

```python
# User: "Analyze the file at /secret/data.txt"

# Step 1: Agent tries file_reader
file_reader(file_path="/secret/data.txt")
# ↓ Fails: Access denied (path not whitelisted)

# Step 2: Agent receives error
# ↓ Intelligent response: "Sorry, I don't have access to that file"

# OR

# Step 3: Agent tries alternative approach
# "Would you like me to read from an allowed directory instead?"
```

## Pattern 7: Tool Parameter Suggestions

### Agent Learns Tool Parameters

```python
# MCP sends tool schema:
{
    "name": "web_search",
    "parameters": {
        "query": "string - search query",
        "num_results": "integer - 1-50, default 5",
        "language": "string - en, es, fr, etc"
    }
}

# Agent sees this and:
# ✓ Knows how many results to request
# ✓ Knows about optional parameters
# ✓ Automatically selects best values
# ✓ No hardcoding needed!
```

## Pattern 8: Fallback Chain

### If Tool Unavailable → Try Alternative

```python
# User: "Calculate 999^999"

# Attempt 1: Try calculator tool
calculator(expression="999**999")
# ✓ Success! Returns huge number

# User: "Tell me about quantum computing"

# Attempt 1: Try web_search
web_search(query="quantum computing")
# ✓ Success! Returns articles

# Attempt 2 (if failed): Try arxiv_search
arxiv_search(query="quantum computing")
# ✓ Alternative: Returns research papers

# Attempt 3 (if all failed): Generate without tools
# "Based on my training data..."
```

## Pattern 9: Multi-Tool Response

### Single Query Using Multiple Tools

```python
# User: "Get me the latest AI research and tell me current stock prices"

# Agent executes in sequence (or parallel):
1. arxiv_search(query="artificial intelligence")
   ↓ Returns: [{title, authors, arxiv_id}, ...]

2. stock_price(symbol="NVIDIA")
   ↓ Returns: {price: $875.50, change: +2.3%}

3. stock_price(symbol="GOOGLE")
   ↓ Returns: {price: $2845.30, change: -0.5%}

# Final response combines all:
"Latest AI research shows... 
NVIDIA is trading at $875.50 (up 2.3%)
Google is at $2845.30 (down 0.5%)"
```

## Pattern 10: Custom Tool Metadata

### Add Tool Hints for Agent

```python
# In MCP tool definition, add metadata:

Tool(
    name="arxiv_search",
    description="Search arXiv for research papers",
    metadata={
        "category": "research",
        "cost": "network_io",
        "latency": "1-3s",
        "cache_ttl": "3600",
        "best_for": ["research queries", "literature review"]
    },
    inputSchema={...}
)

# Agent can use metadata to:
# ✓ Avoid expensive tools when not needed
# ✓ Batch similar requests
# ✓ Choose fastest tool for task
```

## Integration with Existing Features

### How MCP Works With Existing Chat

```
Old Architecture:
User → Frontend → Backend Chat Route → Hardcoded Tools → Response

New Architecture (with MCP):
User → Frontend → Backend Chat Route → MCP Agent → MCP Tools → Response
                                         ↓
                                    Same response format!
                                    Same streaming!
                                    Same UI!
                                    Same frontend!
```

### Switching Between Tool Systems

```bash
# Option 1: Use handwritten tools (original)
POST /api/chat
└─ Uses: app/ai/chat_graph.py (old agent)

# Option 2: Use MCP tools (new)
POST /api/mcp/chat
└─ Uses: app/ai/mcp_agent.py (new agent)

# Option 3: Use both!
POST /api/chat
├─ Falls back to MCP if tool not found
└─ Gradual migration path
```

## Migration Path: Old Tools → MCP

### Phase 1: Run Both in Parallel

```python
# backend/app/ai/hybrid_agent.py

class HybridAgent:
    async def run(self, query):
        try:
            # Try new MCP-based approach first
            return await self.mcp_agent.run(query)
        except Exception as e:
            logger.warning(f"MCP failed, falling back: {e}")
            # Fall back to old hardcoded tools
            return await self.legacy_agent.run(query)
```

### Phase 2: Monitor and Verify

```bash
# Track which agent handles requests
logs:
├─ MCP: 85%
├─ Legacy: 15% (only fallback)
└─ Conclusion: Safe to fully migrate
```

### Phase 3: Full Migration

```bash
# Replace old endpoint with MCP
# DELETE: POST /api/chat → old agent
# REPLACE: POST /api/mcp/chat → new agent
# No frontend changes needed!
```

## Example: Complete Tool Suite

### Starter Kit (8 Essential Tools)

```python
1. calculator       - Math expressions
2. web_search      - Web information
3. file_reader     - File access
4. code_executor   - Code execution
5. database_query  - SQL queries
6. arxiv_search    - Research papers
7. json_parser     - JSON validation
8. text_analyzer   - Text statistics
```

### Extended Kit (Add These)

```python
9. weather         - Weather data
10. email_validator - Email validation
11. stock_price    - Financial data
12. translate      - Language translation
13. image_analyzer - Image processing
14. pdf_reader     - PDF extraction
15. api_call       - Generic HTTP
16. db_explorer    - Schema inspection
```

### Enterprise Kit (Add These)

```python
17. elasticsearch - Search engine
18. slack_message - Notifications
19. calendar      - Scheduling
20. crm_query     - CRM integration
21. analytics     - Data analytics
22. ml_model      - Model inference
23. cache_manager - Caching layer
24. rate_limiter  - Usage limits
```

## Performance Optimization Techniques

### 1. Parallel Tool Execution

```python
# Instead of sequential:
# tool_a() → tool_b() → tool_c()  [3s]

# Run in parallel:
# task_a = asyncio.create_task(tool_a())
# task_b = asyncio.create_task(tool_b())
# task_c = asyncio.create_task(tool_c())
# await asyncio.gather(task_a, task_b, task_c)  [1s]
```

### 2. Result Caching

```python
# Same query asked twice:
# First: calculator(expression="2+2") → 2.5ms
# Cache hit for 5 minutes
# Second: calculator(expression="2+2") → <1ms (from cache)
```

### 3. Lazy Loading

```python
# Tools loaded only when needed
# Not all 24 tools initialized upfront
# First use → Initialize → Cache for lifetime
```

### 4. Batch Processing

```python
# Instead of 3 separate calls:
# web_search("AI")
# web_search("ML")
# web_search("DL")

# Batch similar requests into one super-query
```

---

These patterns demonstrate how MCP enables flexible, maintainable AI applications while keeping the agent logic and frontend completely unchanged.
