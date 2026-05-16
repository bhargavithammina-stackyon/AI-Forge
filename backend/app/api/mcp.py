"""
MCP Agent API routes
Demonstrates agent using MCP tools - no changes to frontend required
"""
import asyncio
import json
import logging
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.core.security import get_current_user
from app.ai.mcp_agent import get_mcp_agent
from app.mcp import get_tool_registry, get_mcp_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/mcp", tags=["MCP Agent"])


class ChatRequest(BaseModel):
    """Chat request with message"""

    message: str


class ToolsListResponse(BaseModel):
    """List of available tools"""

    tools: list
    total: int


@router.post("/chat")
async def chat_with_mcp_agent(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    Chat endpoint using MCP agent

    No frontend changes needed - streaming works the same way
    """

    async def generate():
        """Stream responses from agent"""
        try:
            agent = await get_mcp_agent()

            # Stream intermediate steps
            async def stream_writer(response):
                # Convert to JSON and stream
                yield f"data: {json.dumps(response.dict())}\n\n"

            result = await agent.run(request.message, stream_writer)

            # Stream final result
            yield f"data: {json.dumps({'type': 'final_response', 'content': result})}\n\n"

        except Exception as e:
            logger.error(f"Chat error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@router.get("/tools")
async def list_available_tools(
    current_user: dict = Depends(get_current_user),
):
    """
    List all available MCP tools
    """
    try:
        registry = await get_tool_registry()
        tools = registry.get_all_tools()

        return ToolsListResponse(
            tools=[
                {
                    "name": tool.name,
                    "description": tool.description,
                    "schema": tool.inputSchema.dict(),
                }
                for tool in tools
            ],
            total=len(tools),
        )

    except Exception as e:
        logger.error(f"Failed to list tools: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tools/reload")
async def reload_tools(
    current_user: dict = Depends(get_current_user),
):
    """
    Reload tools from MCP server
    """
    try:
        mcp_client = await get_mcp_client()
        tools = await mcp_client.discover_tools(force_refresh=True)

        return {
            "success": True,
            "tools_loaded": len(tools),
            "tool_names": [tool.name for tool in tools],
        }

    except Exception as e:
        logger.error(f"Failed to reload tools: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def mcp_health():
    """
    Check MCP server health
    """
    try:
        mcp_client = await get_mcp_client()
        tools = await mcp_client.discover_tools()

        return {
            "status": "healthy",
            "mcp_server_url": mcp_client.mcp_server_url,
            "tools_available": len(tools),
        }

    except Exception as e:
        logger.error(f"MCP server health check failed: {e}")
        raise HTTPException(status_code=503, detail=f"MCP server unavailable: {e}")
