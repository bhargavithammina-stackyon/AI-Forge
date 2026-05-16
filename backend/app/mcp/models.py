"""
MCP (Model Context Protocol) data models and types
"""
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field


class ToolParameter(BaseModel):
    """Tool input parameter definition"""

    type: str
    description: str
    enum: Optional[List[str]] = None
    default: Optional[Any] = None


class ToolInputSchema(BaseModel):
    """Tool input schema"""

    type: str = "object"
    properties: Dict[str, ToolParameter]
    required: List[str]


class MCPTool(BaseModel):
    """MCP Tool definition"""

    name: str
    description: str
    inputSchema: ToolInputSchema


class ToolCall(BaseModel):
    """Tool call request"""

    tool_name: str = Field(..., alias="tool")
    tool_input: Dict[str, Any] = Field(..., alias="input")

    class Config:
        populate_by_name = True


class ToolResult(BaseModel):
    """Tool execution result"""

    tool_name: str
    success: bool
    result: Union[str, Dict[str, Any]]
    error: Optional[str] = None
    execution_time_ms: Optional[float] = None


class MCPResponse(BaseModel):
    """MCP Server response"""

    tool_name: str
    result: Union[str, Dict[str, Any]]
    execution_time_ms: Optional[float] = None


class AgentStep(BaseModel):
    """Single step in agent workflow"""

    step_number: int
    action: str
    tool_name: Optional[str] = None
    tool_input: Optional[Dict[str, Any]] = None
    tool_result: Optional[ToolResult] = None
    thought: Optional[str] = None
    timestamp: Optional[str] = None


class AgentResponse(BaseModel):
    """Agent streaming response"""

    type: str  # "thought", "tool_use", "tool_result", "final_answer", "error"
    content: Union[str, Dict[str, Any]]
    tool_name: Optional[str] = None
    tool_input: Optional[Dict[str, Any]] = None
    step_number: Optional[int] = None
