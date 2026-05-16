import asyncio
import json
import logging
from typing import Any

from app.mcp.client import get_mcp_client
from app.mcp.config import mcp_settings

logger = logging.getLogger(__name__)


class MCPArxivClient:
    """Thin MCP wrapper for arXiv tools with retries and response parsing."""

    def __init__(
        self,
        timeout_seconds: int = mcp_settings.MCP_ARXIV_TIMEOUT,
        max_retries: int = mcp_settings.MCP_ARXIV_RETRIES,
        default_max_results: int = mcp_settings.MCP_ARXIV_MAX_RESULTS,
    ):
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.default_max_results = default_max_results

    async def _call_tool(self, tool_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        mcp_client = await get_mcp_client()
        last_error: Exception | None = None

        for attempt in range(1, self.max_retries + 1):
            try:
                result = await asyncio.wait_for(
                    mcp_client.execute_tool(tool_name, payload),
                    timeout=self.timeout_seconds,
                )
                if not result.success:
                    raise RuntimeError(result.error or f"{tool_name} failed")

                raw = result.result
                if isinstance(raw, str):
                    try:
                        parsed = json.loads(raw)
                    except json.JSONDecodeError:
                        parsed = {"result": raw}
                elif isinstance(raw, dict):
                    parsed = raw
                else:
                    parsed = {"result": raw}

                return parsed
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "MCP tool call failed (tool=%s attempt=%s/%s): %s",
                    tool_name,
                    attempt,
                    self.max_retries,
                    exc,
                )
                if attempt < self.max_retries:
                    await asyncio.sleep(0.5 * attempt)

        raise RuntimeError(f"MCP tool {tool_name} failed after retries: {last_error}")

    async def search_arxiv(self, query: str, max_results: int | None = None) -> list[dict[str, Any]]:
        max_results = max_results or self.default_max_results
        data = await self._call_tool("search_arxiv", {"query": query, "max_results": max_results})
        papers = data.get("papers", [])
        return papers if isinstance(papers, list) else []

    async def get_paper_details(self, arxiv_id: str) -> dict[str, Any]:
        return await self._call_tool("get_paper_details", {"arxiv_id": arxiv_id})
