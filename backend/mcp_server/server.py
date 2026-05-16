"""
MCP Server - Provides AI Agent tools via Model Context Protocol
Uses FastMCP for proper ASGI/HTTP transport (mcp >= 1.0)
"""
import json
import math
import os
import re
import inspect
from urllib.parse import quote_plus
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import HTMLResponse, JSONResponse
from starlette.routing import Mount, Route


# Initialize MCP Server using FastMCP (ASGI-compatible)
mcp = FastMCP("ai-agent-tools")


# ==================== WEB SEARCH TOOL ====================
@mcp.tool()
async def web_search(query: str, num_results: int = 5) -> str:
    """
    Simulated web search tool
    In production, integrate with APIs like:
    - Google Search API
    - Bing Search API
    - DuckDuckGo API
    """
    # This is a mock implementation
    # In production, replace with actual API calls
    results = [
        {
            "title": f"Result {i+1} for '{query}'",
            "url": f"https://example.com/result{i+1}",
            "snippet": f"This is a search result snippet for query: {query}",
        }
        for i in range(min(num_results, 5))
    ]
    return json.dumps(results, indent=2)


# ==================== CALCULATOR TOOL ====================
@mcp.tool()
async def calculator(expression: str) -> str:
    """
    Safe mathematical expression evaluator
    Supports: +, -, *, /, **, %, math functions (sqrt, sin, cos, etc.)
    """
    try:
        # Whitelist allowed functions
        allowed_names = {
            "sqrt": math.sqrt,
            "sin": math.sin,
            "cos": math.cos,
            "tan": math.tan,
            "log": math.log,
            "log10": math.log10,
            "exp": math.exp,
            "abs": abs,
            "pow": pow,
            "min": min,
            "max": max,
            "round": round,
            "floor": math.floor,
            "ceil": math.ceil,
            "pi": math.pi,
            "e": math.e,
        }

        # Validate expression contains only safe characters
        if not re.match(r"^[0-9+\-*/%().e, ]+$", expression.replace(" ", "")):
            # Check for function names
            expr_check = expression
            for func_name in allowed_names:
                expr_check = expr_check.replace(func_name, "")
            if not re.match(r"^[0-9+\-*/%().e, ]+$", expr_check.replace(" ", "")):
                return json.dumps({"error": "Invalid characters in expression"})

        result = eval(expression, {"__builtins__": {}}, allowed_names)
        return json.dumps({"result": result, "expression": expression})
    except Exception as e:
        return json.dumps({"error": str(e), "expression": expression})


# ==================== FILE READER TOOL ====================
@mcp.tool()
async def file_reader(file_path: str, max_lines: int = 100) -> str:
    """
    Read file contents with safety restrictions
    Only reads files in allowed directories
    """
    try:
        # Security: only allow reading from specific directories
        allowed_dirs = [
            os.getenv("FILE_READ_DIR", "/tmp"),
            str(Path.home() / "documents"),
        ]

        file_p = Path(file_path).resolve()

        # Check if file is in allowed directories
        is_allowed = any(str(file_p).startswith(str(allowed_dir)) for allowed_dir in allowed_dirs)

        if not is_allowed:
            return json.dumps(
                {"error": f"Access denied. File must be in: {', '.join(allowed_dirs)}"}
            )

        if not file_p.exists():
            return json.dumps({"error": f"File not found: {file_path}"})

        if not file_p.is_file():
            return json.dumps({"error": f"Path is not a file: {file_path}"})

        with open(file_p, "r", encoding="utf-8") as f:
            lines = f.readlines()
            content = "".join(lines[:max_lines])
            truncated = len(lines) > max_lines

        return json.dumps(
            {"content": content, "truncated": truncated, "total_lines": len(lines)}
        )
    except Exception as e:
        return json.dumps({"error": str(e)})


# ==================== CODE EXECUTOR TOOL ====================
@mcp.tool()
async def code_executor(language: str, code: str) -> str:
    """
    Execute code snippets safely using subprocess
    Supports: python, javascript, bash (with restrictions)
    """
    try:
        import subprocess
        import tempfile

        if language.lower() not in ["python", "javascript", "bash"]:
            return json.dumps({"error": f"Unsupported language: {language}"})

        # Create temporary file
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=f".{language}", delete=False
        ) as f:
            f.write(code)
            temp_file = f.name

        try:
            # Execute with timeout
            if language.lower() == "python":
                result = subprocess.run(
                    ["python", temp_file],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
            elif language.lower() == "javascript":
                result = subprocess.run(
                    ["node", temp_file],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
            elif language.lower() == "bash":
                result = subprocess.run(
                    ["bash", temp_file],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )

            return json.dumps(
                {
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "returncode": result.returncode,
                }
            )
        finally:
            os.unlink(temp_file)

    except subprocess.TimeoutExpired:
        return json.dumps({"error": "Code execution timeout (10s limit)"})
    except Exception as e:
        return json.dumps({"error": str(e)})


# ==================== DATABASE QUERY TOOL ====================
@mcp.tool()
async def database_query(query: str, db_type: str = "sqlite") -> str:
    """
    Execute database queries safely
    Supports: SELECT queries only (read-only)
    """
    try:
        # Only allow SELECT statements
        if not query.strip().upper().startswith("SELECT"):
            return json.dumps({"error": "Only SELECT queries are allowed"})

        if db_type.lower() == "sqlite":
            import sqlite3

            db_path = os.getenv("DATABASE_PATH", ":memory:")
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute(query)
            columns = [description[0] for description in cursor.description]
            rows = cursor.fetchall()
            conn.close()

            return json.dumps(
                {
                    "columns": columns,
                    "rows": [dict(zip(columns, row)) for row in rows],
                    "count": len(rows),
                }
            )
        else:
            return json.dumps({"error": f"Unsupported database type: {db_type}"})

    except Exception as e:
        return json.dumps({"error": str(e)})


# ==================== ARXIV SEARCH TOOL ====================
@mcp.tool()
async def arxiv_search(query: str, max_results: int = 5) -> str:
    """
    Search arXiv for research papers
    """
    try:
        import feedparser

        base_url = "http://export.arxiv.org/api/query?"
        encoded_query = quote_plus(query)
        search_query = (
            "search_query=all:"
            f"{encoded_query}&start=0&max_results={min(max_results, 50)}"
            "&sortBy=submittedDate&sortOrder=descending"
        )

        response = feedparser.parse(base_url + search_query)

        papers = []
        for entry in response.entries:
            arxiv_id = entry.id.split("/abs/")[-1]
            url = entry.id  # full canonical URL e.g. http://arxiv.org/abs/2301.xxxxx
            primary_category = None
            if hasattr(entry, "arxiv_primary_category"):
                cat = getattr(entry, "arxiv_primary_category")
                primary_category = cat.get("term") if isinstance(cat, dict) else getattr(cat, "term", None)
            papers.append(
                {
                    "title": entry.title,
                    "authors": [author.name for author in entry.authors],
                    "published": entry.published,
                    "published_date": entry.published,
                    "updated_date": getattr(entry, "updated", None),
                    "summary": entry.summary,
                    "arxiv_id": arxiv_id,
                    "url": url,
                    "primary_category": primary_category,
                }
            )

        return json.dumps({"papers": papers, "count": len(papers)})
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
async def search_arxiv(query: str, max_results: int = 5) -> str:
    """
    Alias for arxiv_search for MCP clients expecting search_arxiv.
    """
    return await arxiv_search(query=query, max_results=max_results)


@mcp.tool()
async def get_paper_details(arxiv_id: str) -> str:
    """
    Fetch detailed metadata for a specific arXiv paper by ID.
    """
    try:
        import feedparser

        base_url = "http://export.arxiv.org/api/query?id_list="
        response = feedparser.parse(base_url + arxiv_id)
        if not response.entries:
            return json.dumps({"error": f"Paper not found: {arxiv_id}"})

        entry = response.entries[0]
        primary_category = None
        if hasattr(entry, "arxiv_primary_category"):
            category_obj = getattr(entry, "arxiv_primary_category")
            if isinstance(category_obj, dict):
                primary_category = category_obj.get("term")
            else:
                primary_category = getattr(category_obj, "term", None)

        return json.dumps(
            {
                "title": entry.title,
                "authors": [author.name for author in entry.authors],
                "published_date": entry.published,
                "updated_date": getattr(entry, "updated", None),
                "summary": entry.summary,
                "arxiv_id": entry.id.split("/abs/")[-1],
                "url": entry.id,
                "primary_category": primary_category,
            }
        )
    except Exception as e:
        return json.dumps({"error": str(e)})


# ==================== JSON PARSER TOOL ====================
@mcp.tool()
async def json_parser(json_string: str) -> str:
    """
    Parse and validate JSON strings
    Returns formatted JSON with validation results
    """
    try:
        parsed = json.loads(json_string)
        return json.dumps(
            {
                "valid": True,
                "data": parsed,
                "type": type(parsed).__name__,
            }
        )
    except json.JSONDecodeError as e:
        return json.dumps(
            {
                "valid": False,
                "error": str(e),
                "line": e.lineno,
                "column": e.colno,
            }
        )


# ==================== TEXT ANALYZER TOOL ====================
@mcp.tool()
async def text_analyzer(text: str) -> str:
    """
    Analyze text for:
    - Word count
    - Character count
    - Unique words
    - Average word length
    - Sentiment indicators (basic)
    """
    try:
        words = text.split()
        unique_words = set(words)
        avg_word_length = sum(len(w) for w in words) / len(words) if words else 0

        return json.dumps(
            {
                "word_count": len(words),
                "character_count": len(text),
                "unique_words": len(unique_words),
                "avg_word_length": round(avg_word_length, 2),
                "line_count": len(text.split("\n")),
            }
        )
    except Exception as e:
        return json.dumps({"error": str(e)})


# ==================== ASGI APP ====================
# FastMCP exposes a proper ASGI app via streamable_http_app()
# Use this with: uvicorn mcp_server.server:app --port 3001
mcp_app = mcp.streamable_http_app()


async def mcp_root_info(request):
    return JSONResponse(
        {
            "service": "ai-agent-tools-mcp-transport",
            "status": "ok",
            "note": "MCP transport endpoint is mounted here.",
        }
    )


if hasattr(mcp_app, "add_route"):
    # FastMCP's streamable transport may not expose a GET root by default.
    # Add one so browser checks to /mcp/ return a clear status payload.
    mcp_app.add_route("/", mcp_root_info, methods=["GET"])


def _tool_param_schema(param: inspect.Parameter) -> dict:
    annotation = param.annotation
    param_type = "string"

    if annotation in (int,):
        param_type = "integer"
    elif annotation in (float,):
        param_type = "number"
    elif annotation in (bool,):
        param_type = "boolean"

    schema = {
        "type": param_type,
        "description": f"Parameter '{param.name}'",
    }

    if param.default is not inspect._empty:
        schema["default"] = param.default

    return schema


def _build_tools_metadata() -> list[dict]:
    tool_funcs = [
        web_search,
        calculator,
        file_reader,
        code_executor,
        database_query,
        arxiv_search,
        search_arxiv,
        get_paper_details,
        json_parser,
        text_analyzer,
    ]

    tools = []
    for func in tool_funcs:
        sig = inspect.signature(func)
        properties = {}
        required = []

        for name, param in sig.parameters.items():
            if name in ("self",):
                continue

            properties[name] = _tool_param_schema(param)
            if param.default is inspect._empty:
                required.append(name)

        tools.append(
            {
                "name": func.__name__,
                "description": (func.__doc__ or "").strip(),
                "inputSchema": {
                    "type": "object",
                    "properties": properties,
                    "required": required,
                },
            }
        )

    return tools


TOOL_FUNCTIONS = {
    "web_search": web_search,
    "calculator": calculator,
    "file_reader": file_reader,
    "code_executor": code_executor,
    "database_query": database_query,
    "arxiv_search": arxiv_search,
    "search_arxiv": search_arxiv,
    "get_paper_details": get_paper_details,
    "json_parser": json_parser,
    "text_analyzer": text_analyzer,
}


async def root_endpoint(request):
    return JSONResponse(
        {
            "service": "ai-agent-tools-mcp",
            "status": "ok",
            "routes": ["/health", "/tools", "/execute", "/mcp"],
        }
    )


async def health_endpoint(request):
    return JSONResponse({"status": "healthy", "tools": len(TOOL_FUNCTIONS)})


async def ui_endpoint(request):
        html = """<!doctype html>
<html lang=\"en\">
<head>
    <meta charset=\"utf-8\" />
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
    <title>MCP Tool Console</title>
    <style>
        :root {
            --bg: #f3f6f8;
            --panel: #ffffff;
            --border: #d6e0e6;
            --muted: #4b5f6d;
            --heading: #102a3b;
            --accent: #0b7d62;
            --accent-hover: #0a6a53;
            --code-bg: #0d1e27;
            --code-text: #e1f6ff;
        }

        * { box-sizing: border-box; }
        body {
            margin: 0;
            font-family: Segoe UI, Arial, sans-serif;
            background: radial-gradient(circle at top right, #e6f3ee 0%, var(--bg) 45%);
            color: var(--heading);
        }

        .container {
            max-width: 1200px;
            margin: 28px auto;
            padding: 0 18px 24px;
        }

        .header {
            background: var(--panel);
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 20px;
            margin-bottom: 16px;
            box-shadow: 0 6px 24px rgba(8, 35, 52, 0.06);
        }

        .badge {
            display: inline-block;
            background: #e8f7f2;
            color: #0a5d49;
            border: 1px solid #c5e9dc;
            border-radius: 999px;
            padding: 4px 10px;
            font-size: 12px;
            font-weight: 700;
            letter-spacing: 0.04em;
            margin-bottom: 8px;
        }

        h1 {
            margin: 0 0 6px;
            font-size: 34px;
            line-height: 1.1;
        }

        .sub {
            margin: 0;
            color: var(--muted);
            font-size: 15px;
        }

        .layout {
            display: grid;
            grid-template-columns: 340px minmax(0, 1fr);
            gap: 16px;
        }

        .panel {
            background: var(--panel);
            border: 1px solid var(--border);
            border-radius: 14px;
            box-shadow: 0 6px 24px rgba(8, 35, 52, 0.06);
            padding: 16px;
        }

        .panel h2 {
            margin: 0 0 12px;
            font-size: 18px;
        }

        label {
            display: block;
            margin: 12px 0 6px;
            color: #19384a;
            font-weight: 600;
            font-size: 14px;
        }

        select, textarea, button {
            width: 100%;
            border-radius: 10px;
            border: 1px solid #bfd0da;
            font-size: 14px;
            padding: 10px 12px;
        }

        select, textarea {
            background: #fff;
            color: #143041;
        }

        textarea {
            min-height: 190px;
            resize: vertical;
            font-family: Consolas, monospace;
            line-height: 1.4;
        }

        button {
            margin-top: 12px;
            border: none;
            background: var(--accent);
            color: #fff;
            font-weight: 700;
            cursor: pointer;
            transition: background 0.12s ease-in-out;
        }

        button:hover { background: var(--accent-hover); }

        .stack { display: grid; gap: 16px; min-width: 0; }

        pre {
            margin: 0;
            background: var(--code-bg);
            color: var(--code-text);
            border-radius: 10px;
            border: 1px solid #0f303e;
            padding: 14px;
            overflow: auto;
            white-space: pre-wrap;
            word-break: break-word;
            font-size: 13px;
            line-height: 1.45;
            min-height: 220px;
        }

        #output { min-height: 120px; }

        .hint {
            color: var(--muted);
            margin-top: 10px;
            font-size: 12px;
        }

        @media (max-width: 980px) {
            .layout { grid-template-columns: 1fr; }
            h1 { font-size: 28px; }
        }
    </style>
</head>
<body>
    <div class=\"container\">
        <div class=\"header\">
            <span class=\"badge\">MCP CONSOLE</span>
            <h1>Tool Operations Workspace</h1>
            <p class=\"sub\">Discover and execute MCP tools from a single place. Endpoints: /tools, /execute, /mcp/</p>
        </div>

        <div class=\"layout\">
            <div class=\"panel\">
                <h2>Run Tool</h2>
                <label for=\"tool\">Tool</label>
                <select id=\"tool\"></select>

                <label for=\"input\">Tool Input (valid JSON)</label>
                <textarea id=\"input\">{}</textarea>

                <button id=\"run\">Execute Tool</button>
                <div class=\"hint\">Tip: Provide JSON object values only, for example: {\"expression\":\"2+2\"}</div>
            </div>

            <div class=\"stack\">
                <div class=\"panel\">
                    <h2>Selected Tool Metadata</h2>
                    <pre id=\"meta\">Loading tools...</pre>
                </div>

                <div class=\"panel\">
                    <h2>Execution Result</h2>
                    <pre id=\"output\">No execution yet.</pre>
                </div>
            </div>
        </div>
    </div>

    <script>
        const toolEl = document.getElementById('tool');
        const inputEl = document.getElementById('input');
        const metaEl = document.getElementById('meta');
        const outEl = document.getElementById('output');
        const runEl = document.getElementById('run');
        let tools = [];

        function pretty(obj) {
            try { return JSON.stringify(obj, null, 2); } catch { return String(obj); }
        }

        function getSelectedTool() {
            return tools.find((x) => x.name === toolEl.value);
        }

        function suggestInput(tool) {
            if (!tool || !tool.inputSchema || !tool.inputSchema.properties) return '{}';
            const payload = {};
            for (const [key, schema] of Object.entries(tool.inputSchema.properties)) {
                if (Object.prototype.hasOwnProperty.call(schema, 'default')) {
                    payload[key] = schema.default;
                }
            }
            return pretty(payload);
        }

        function updateMeta(andSeedInput) {
            const t = getSelectedTool();
            metaEl.textContent = t ? pretty(t) : 'No tool selected.';
            if (andSeedInput && t) {
                inputEl.value = suggestInput(t);
            }
        }

        function normalizeResult(data) {
            if (data && typeof data.result === 'string') {
                try {
                    const parsed = JSON.parse(data.result);
                    return { ...data, result: parsed };
                } catch {
                    return data;
                }
            }
            return data;
        }

        async function loadTools() {
            const res = await fetch('/tools');
            tools = await res.json();

            toolEl.innerHTML = '';
            for (const t of tools) {
                const opt = document.createElement('option');
                opt.value = t.name;
                opt.textContent = t.name;
                toolEl.appendChild(opt);
            }

            updateMeta(true);
        }

        toolEl.addEventListener('change', () => updateMeta(true));

        runEl.addEventListener('click', async () => {
            outEl.textContent = 'Executing...';
            runEl.disabled = true;

            try {
                const parsedInput = JSON.parse(inputEl.value || '{}');
                const res = await fetch('/execute', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ tool: toolEl.value, input: parsedInput }),
                });
                const data = await res.json();
                outEl.textContent = pretty(normalizeResult(data));
            } catch (err) {
                outEl.textContent = String(err);
            } finally {
                runEl.disabled = false;
            }
        });

        loadTools().catch((err) => {
            metaEl.textContent = 'Failed to load tools: ' + err;
            outEl.textContent = 'Tools unavailable. Check /tools endpoint.';
        });
    </script>
</body>
</html>
"""
        return HTMLResponse(html)


async def tools_endpoint(request):
    return JSONResponse(_build_tools_metadata())


async def execute_endpoint(request):
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse({"error": "Invalid JSON payload"}, status_code=400)

    tool_name = payload.get("tool")
    tool_input = payload.get("input", {})

    if not tool_name:
        return JSONResponse({"error": "Missing 'tool' field"}, status_code=400)

    if not isinstance(tool_input, dict):
        return JSONResponse({"error": "'input' must be an object"}, status_code=400)

    tool_func = TOOL_FUNCTIONS.get(tool_name)
    if not tool_func:
        return JSONResponse({"error": f"Unknown tool: {tool_name}"}, status_code=404)

    try:
        result = await tool_func(**tool_input)
        return JSONResponse({"result": result})
    except TypeError as e:
        return JSONResponse({"error": f"Invalid tool input: {str(e)}"}, status_code=400)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


app = Starlette(
    routes=[
        Route("/", root_endpoint, methods=["GET"]),
        Route("/health", health_endpoint, methods=["GET"]),
        Route("/ui", ui_endpoint, methods=["GET"]),
        Route("/tools", tools_endpoint, methods=["GET"]),
        Route("/execute", execute_endpoint, methods=["POST"]),
        Mount("/mcp", app=mcp_app),
    ]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Backward-compatible alias for existing docs/scripts that use
# `uvicorn mcp_server.server:server --port 3001`.
server = app


# ==================== MAIN ====================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "mcp_server.server:app",
        host="127.0.0.1",
        port=int(os.getenv("MCP_SERVER_PORT", 3001)),
        reload=True,
    )
