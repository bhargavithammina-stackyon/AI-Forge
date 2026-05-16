"""
MCP (Model Context Protocol) integration module
"""
from .client import MCPClient, get_mcp_client, close_mcp_client
from .arxiv_client import MCPArxivClient
from .models import (
    MCPTool,
    ToolCall,
    ToolResult,
    MCPResponse,
    AgentStep,
    AgentResponse,
)
from .registry import ToolRegistry, get_tool_registry, reset_tool_registry

__all__ = [
    "MCPClient",
    "get_mcp_client",
    "close_mcp_client",
    "MCPArxivClient",
    "MCPTool",
    "ToolCall",
    "ToolResult",
    "MCPResponse",
    "AgentStep",
    "AgentResponse",
    "ToolRegistry",
    "get_tool_registry",
    "reset_tool_registry",
]
