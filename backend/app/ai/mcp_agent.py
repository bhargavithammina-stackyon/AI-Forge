"""
LangGraph Agent with MCP Tool Integration

This agent remains unchanged in structure and logic, but now uses MCP tools
dynamically instead of hardcoded tool functions.
"""
import asyncio
import json
import logging
from typing import Any, Dict, List, Optional, Union
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.types import StreamWriter
from pydantic import BaseModel, Field

from app.ai.llm import get_chat_llm
from app.ai.chains.chat_chain import _load_system_prompt
from app.mcp import get_mcp_client, get_tool_registry, ToolResult, AgentResponse
from app.core.config import settings

logger = logging.getLogger(__name__)


class AgentState(BaseModel):
    """Agent state for LangGraph"""

    messages: List[BaseMessage] = Field(default_factory=list)
    user_input: str
    final_response: Optional[str] = None
    tool_calls: List[Dict[str, Any]] = Field(default_factory=list)
    step_count: int = 0
    max_iterations: int = 10


class MCPToolAgent:
    """
    LangGraph agent that uses MCP-provided tools
    
    Key principle: Agent logic remains unchanged, only tool execution changes
    """

    def __init__(self):
        self.llm, self.model_name = get_chat_llm()
        self.mcp_client = None
        self.tool_registry = None
        self.graph = None

    async def initialize(self) -> None:
        """Initialize agent and load tools from MCP"""
        self.mcp_client = await get_mcp_client()
        self.tool_registry = await get_tool_registry()
        self._build_graph()

    def _build_graph(self) -> None:
        """Build LangGraph workflow"""
        workflow = StateGraph(AgentState)

        # Add nodes
        workflow.add_node("think", self._think_node)
        workflow.add_node("use_tool", self._use_tool_node)
        workflow.add_node("generate_response", self._generate_response_node)

        # Add edges
        workflow.add_edge("think", "use_tool")
        workflow.add_conditional_edges(
            "use_tool",
            self._should_use_tool,
            {
                "use_tool": "use_tool",
                "generate_response": "generate_response",
            },
        )
        workflow.add_edge("generate_response", END)

        # Set entry point
        workflow.set_entry_point("think")

        self.graph = workflow.compile()

    async def _think_node(self, state: AgentState) -> Dict[str, Any]:
        """
        Agent reasoning step
        LLM decides if a tool is needed and what to call
        """
        state.step_count += 1

        # Get available tools
        tools_info = self.tool_registry.get_tools_for_agent()

        # Create system prompt
        system_prompt = self._create_system_prompt(tools_info)

        # Build messages for LLM
        messages = [SystemMessage(content=system_prompt)] + state.messages + [
            HumanMessage(content=state.user_input)
        ]

        # Call LLM with tools
        response = await asyncio.to_thread(
            self.llm.invoke,
            messages,
            {"system": system_prompt},
        )

        # Parse response
        state.messages.append(response)

        return {"messages": state.messages}

    async def _use_tool_node(self, state: AgentState) -> Dict[str, Any]:
        """
        Execute tool via MCP
        """
        # Extract tool call from last message
        last_message = state.messages[-1]

        if not hasattr(last_message, "tool_calls") or not last_message.tool_calls:
            return {}

        tool_call = last_message.tool_calls[0]
        tool_name = tool_call.get("name", tool_call.get("tool"))
        tool_input = tool_call.get("args", {})

        logger.info(f"Executing tool: {tool_name} with input: {tool_input}")

        try:
            # Validate input
            is_valid, error_msg = await self.mcp_client.validate_tool_input(
                tool_name, tool_input
            )
            if not is_valid:
                raise ValueError(f"Invalid tool input: {error_msg}")

            # Execute tool via MCP
            result = await self.mcp_client.execute_tool(tool_name, tool_input)

            if result.success:
                tool_message_content = result.result
                logger.info(f"Tool {tool_name} succeeded")
            else:
                tool_message_content = f"Error: {result.error}"
                logger.error(f"Tool {tool_name} failed: {result.error}")

            # Add tool result to messages
            tool_message = ToolMessage(
                content=json.dumps(tool_message_content),
                tool_call_id=tool_call.get("id", tool_name),
                name=tool_name,
            )
            state.messages.append(tool_message)
            state.tool_calls.append(
                {
                    "tool": tool_name,
                    "input": tool_input,
                    "result": tool_message_content,
                    "success": result.success,
                }
            )

            return {"messages": state.messages, "tool_calls": state.tool_calls}

        except Exception as e:
            logger.error(f"Tool execution failed: {e}")
            error_message = ToolMessage(
                content=f"Error executing {tool_name}: {str(e)}",
                tool_call_id=tool_name,
                name=tool_name,
            )
            state.messages.append(error_message)
            return {"messages": state.messages}

    async def _generate_response_node(self, state: AgentState) -> Dict[str, Any]:
        """
        Generate final response from agent
        """
        synthesis_messages = state.messages + [
            HumanMessage(
                content=(
                    "Provide the final concise answer to the user based on the prior tool results. "
                    "Do not call more tools."
                )
            )
        ]

        # Call LLM to generate final answer
        response = await asyncio.to_thread(
            self.llm.invoke,
            synthesis_messages,
        )

        state.final_response = response.content
        return {"final_response": state.final_response}

    def _should_use_tool(self, state: AgentState) -> str:
        """Determine if another tool call is needed"""
        # Check if we've reached max iterations
        if state.step_count >= state.max_iterations:
            return "generate_response"

        # Check if last message contains tool calls
        if state.messages and hasattr(state.messages[-1], "tool_calls"):
            if state.messages[-1].tool_calls:
                return "use_tool"

        return "generate_response"

    def _create_system_prompt(self, tools_info: List[Dict]) -> str:
        """Use the same system prompt source as the existing chat chain."""
        _ = tools_info
        return _load_system_prompt()

    async def run(
        self, user_input: str, stream_writer: Optional[StreamWriter] = None
    ) -> Dict[str, Any]:
        """
        Run agent with streaming support

        Args:
            user_input: User query
            stream_writer: Optional writer for streaming responses

        Yields:
            Agent responses
        """
        state = AgentState(user_input=user_input)

        # Initialize if needed
        if not self.graph:
            await self.initialize()

        try:
            final_state = await self.graph.ainvoke(state.model_dump())

            if stream_writer:
                await stream_writer(
                    AgentResponse(
                        type="step",
                        content={"status": "completed"},
                        step_number=int(final_state.get("step_count", 0)),
                    )
                )

            return {
                "success": True,
                "response": final_state.get("final_response"),
                "tool_calls": final_state.get("tool_calls", []),
                "model": self.model_name,
            }

        except Exception as e:
            logger.error(f"Agent execution failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "model": self.model_name,
            }


# Global agent instance
_agent: Optional[MCPToolAgent] = None


async def get_mcp_agent() -> MCPToolAgent:
    """Get or create global agent"""
    global _agent
    if _agent is None:
        _agent = MCPToolAgent()
        await _agent.initialize()
    return _agent
