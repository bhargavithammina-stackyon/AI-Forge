"""
MCP Client - Communicates with MCP Server to execute tools
"""
import asyncio
import httpx
import json
import logging
import time
from typing import Any, Dict, List, Optional
from .models import MCPTool, ToolResult
from .config import mcp_settings

logger = logging.getLogger(__name__)


class MCPClient:
    """Client for interacting with MCP Server"""

    def __init__(self, mcp_server_url: Optional[str] = None):
        """
        Initialize MCP Client

        Args:
            mcp_server_url: URL of MCP server
        """
        resolved_url = (mcp_server_url or mcp_settings.MCP_SERVER_URL).rstrip("/")
        self.mcp_server_url = resolved_url
        self.client = httpx.AsyncClient(timeout=float(mcp_settings.TOOL_TIMEOUT_SECONDS))
        self._tools_cache: Optional[List[MCPTool]] = None
        self._cache_time: Optional[float] = None
        self._cache_ttl = mcp_settings.TOOL_CACHE_TTL_SECONDS

    async def discover_tools(self, force_refresh: bool = False) -> List[MCPTool]:
        """
        Discover available tools from MCP server

        Args:
            force_refresh: Force refresh cache

        Returns:
            List of available tools
        """
        # Check cache
        if (
            not force_refresh
            and self._tools_cache
            and self._cache_time
            and (time.time() - self._cache_time) < self._cache_ttl
        ):
            logger.debug("Returning cached tools")
            return self._tools_cache

        try:
            response = await self.client.get(f"{self.mcp_server_url}/tools")
            response.raise_for_status()

            tools_data = response.json()
            self._tools_cache = [MCPTool(**tool) for tool in tools_data]
            self._cache_time = time.time()

            logger.info(f"Discovered {len(self._tools_cache)} tools from MCP server")
            return self._tools_cache

        except Exception as e:
            logger.error(f"Failed to discover tools: {e}")
            # Return cached tools if available
            if self._tools_cache:
                logger.warning("Returning stale cached tools")
                return self._tools_cache
            raise

    async def execute_tool(
        self,
        tool_name: str,
        tool_input: Dict[str, Any],
    ) -> ToolResult:
        """
        Execute tool via MCP server

        Args:
            tool_name: Name of tool to execute
            tool_input: Input parameters for tool

        Returns:
            Tool execution result
        """
        start_time = time.time()

        try:
            payload = {
                "tool": tool_name,
                "input": tool_input,
            }

            response = await self.client.post(
                f"{self.mcp_server_url}/execute",
                json=payload,
            )
            response.raise_for_status()

            result_data = response.json()
            execution_time = (time.time() - start_time) * 1000  # ms

            logger.info(
                f"Tool '{tool_name}' executed successfully in {execution_time:.2f}ms"
            )

            return ToolResult(
                tool_name=tool_name,
                success=True,
                result=result_data.get("result", ""),
                execution_time_ms=execution_time,
            )

        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            logger.error(f"Tool execution failed: {e}")

            return ToolResult(
                tool_name=tool_name,
                success=False,
                result={},
                error=str(e),
                execution_time_ms=execution_time,
            )

    async def get_tool(self, tool_name: str) -> Optional[MCPTool]:
        """
        Get tool definition by name

        Args:
            tool_name: Name of tool

        Returns:
            Tool definition or None if not found
        """
        tools = await self.discover_tools()
        for tool in tools:
            if tool.name == tool_name:
                return tool
        return None

    async def validate_tool_input(
        self,
        tool_name: str,
        tool_input: Dict[str, Any],
    ) -> tuple[bool, Optional[str]]:
        """
        Validate tool input against schema

        Args:
            tool_name: Tool name
            tool_input: Input to validate

        Returns:
            (is_valid, error_message)
        """
        tool = await self.get_tool(tool_name)
        if not tool:
            return False, f"Tool not found: {tool_name}"

        schema = tool.inputSchema

        # Check required fields
        for required_field in schema.required:
            if required_field not in tool_input:
                return False, f"Missing required field: {required_field}"

        # TODO: Add more validation logic as needed

        return True, None

    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()


# Global MCP client instance
_mcp_client: Optional[MCPClient] = None


async def get_mcp_client() -> MCPClient:
    """Get or create global MCP client"""
    global _mcp_client
    if _mcp_client is None:
        _mcp_client = MCPClient()
    return _mcp_client


async def close_mcp_client():
    """Close global MCP client"""
    global _mcp_client
    if _mcp_client:
        await _mcp_client.close()
        _mcp_client = None
