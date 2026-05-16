"""
Tool Registry - Manages available MCP tools and their metadata
"""
import logging
from typing import Dict, List, Optional
from .client import get_mcp_client
from .models import MCPTool

logger = logging.getLogger(__name__)


class ToolRegistry:
    """Registry for managing available tools from MCP"""

    def __init__(self):
        self._tools: Dict[str, MCPTool] = {}
        self._initialized = False

    async def initialize(self) -> None:
        """Load tools from MCP server"""
        if self._initialized:
            return

        try:
            mcp_client = await get_mcp_client()
            tools = await mcp_client.discover_tools(force_refresh=True)

            self._tools = {tool.name: tool for tool in tools}
            self._initialized = True

            logger.info(f"Tool registry initialized with {len(self._tools)} tools")
            logger.debug(f"Available tools: {list(self._tools.keys())}")

        except Exception as e:
            logger.error(f"Failed to initialize tool registry: {e}")
            raise

    def get_tool(self, tool_name: str) -> Optional[MCPTool]:
        """Get tool by name"""
        return self._tools.get(tool_name)

    def get_all_tools(self) -> List[MCPTool]:
        """Get all tools"""
        return list(self._tools.values())

    def has_tool(self, tool_name: str) -> bool:
        """Check if tool exists"""
        return tool_name in self._tools

    def get_tool_names(self) -> List[str]:
        """Get list of all tool names"""
        return list(self._tools.keys())

    def get_tools_for_agent(self) -> List[Dict]:
        """
        Get tools in format suitable for LangGraph agent

        Returns:
            List of tool definitions
        """
        tools_list = []
        for tool in self._tools.values():
            tools_list.append(
                {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.inputSchema.dict(),
                }
            )
        return tools_list


# Global tool registry instance
_tool_registry: Optional[ToolRegistry] = None


async def get_tool_registry() -> ToolRegistry:
    """Get or create global tool registry"""
    global _tool_registry
    if _tool_registry is None:
        _tool_registry = ToolRegistry()
        await _tool_registry.initialize()
    return _tool_registry


async def reset_tool_registry() -> None:
    """Reset and reinitialize tool registry"""
    global _tool_registry
    _tool_registry = ToolRegistry()
    await _tool_registry.initialize()
