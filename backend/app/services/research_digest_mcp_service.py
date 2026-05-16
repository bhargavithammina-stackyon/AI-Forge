import logging
from collections import defaultdict
from typing import AsyncGenerator

from app.ai.research_digest_mcp_graph import ResearchDigestMCPGraph
from app.db.research_digest_repository import insert_research_digest, list_research_digests
from app.schemas.research_digest import (
    ResearchDigest,
    ResearchDigestProgress,
    ResearchDigestRequest,
)

logger = logging.getLogger(__name__)


class ResearchDigestMCPService:
    """Service for Project 12 MCP-backed research digest generation."""

    def __init__(self):
        self.graph = ResearchDigestMCPGraph()
        self._conversation_memory: dict[str, list[str]] = defaultdict(list)

    @staticmethod
    def _memory_key(user_id: str, conversation_id: str | None) -> str:
        return f"{user_id}:{conversation_id or 'default'}"

    def _get_memory(self, user_id: str, conversation_id: str | None) -> list[str]:
        return list(self._conversation_memory[self._memory_key(user_id, conversation_id)])

    def _append_memory(self, user_id: str, conversation_id: str | None, turns: list[str]) -> None:
        key = self._memory_key(user_id, conversation_id)
        self._conversation_memory[key].extend([t for t in turns if t and t.strip()])
        self._conversation_memory[key] = self._conversation_memory[key][-30:]

    async def _persist_digest(
        self,
        user_id: str,
        request: ResearchDigestRequest,
        digest: ResearchDigest,
    ) -> None:
        try:
            await insert_research_digest(
                user_id=user_id,
                topic=request.topic,
                source="research_mcp",
                conversation_id=request.conversation_id,
                digest=digest.model_dump(),
            )
        except Exception as exc:
            logger.warning("Failed to persist research_mcp digest: %s", exc)

    async def get_history(self, user_id: str, limit: int = 20):
        return await list_research_digests(user_id=user_id, source="research_mcp", limit=limit)

    async def generate_digest_stream(
        self, request: ResearchDigestRequest, user_id: str
    ) -> AsyncGenerator[str, None]:
        logger.info("Starting MCP research digest generation for topic: %s", request.topic)

        prior_memory = self._get_memory(user_id, request.conversation_id)
        merged_history = [*prior_memory, *request.conversation_history]

        try:
            class SimpleStreamWriter:
                def __init__(self):
                    self.items = []

                def __call__(self, item):
                    self.items.append(item)

            writer = SimpleStreamWriter()

            digest = await self.graph.run_async(
                topic=request.topic,
                write=writer,
                max_iterations=request.max_iterations,
                min_evidence_papers=request.min_evidence_papers,
                conversation_history=merged_history,
                follow_up_question=request.follow_up_question,
            )

            self._append_memory(
                user_id,
                request.conversation_id,
                [
                    f"Topic: {request.topic}",
                    f"Follow-up: {request.follow_up_question}" if request.follow_up_question else "",
                    f"Digest summary: {digest.final_summary or digest.topic_overview or digest.summary}",
                ],
            )
            await self._persist_digest(user_id, request, digest)

            for item in writer.items:
                if isinstance(item, ResearchDigestProgress):
                    yield item.model_dump_json() + "\n"

            final_progress = ResearchDigestProgress(
                step="complete",
                current_iteration=digest.search_iterations,
                papers_found=digest.papers_analyzed,
                status_message="MCP research digest completed successfully!",
                digest=digest,
            )
            yield final_progress.model_dump_json() + "\n"

        except Exception as exc:
            logger.error("Error generating MCP research digest: %s", exc)
            error_progress = ResearchDigestProgress(
                step="error",
                current_iteration=0,
                papers_found=0,
                status_message=f"Error: {str(exc)}",
            )
            yield error_progress.model_dump_json() + "\n"

    async def generate_digest(self, request: ResearchDigestRequest, user_id: str) -> ResearchDigest:
        logger.info("Generating MCP research digest for topic: %s", request.topic)

        try:
            prior_memory = self._get_memory(user_id, request.conversation_id)
            merged_history = [*prior_memory, *request.conversation_history]

            digest = await self.graph.run_async(
                topic=request.topic,
                max_iterations=request.max_iterations,
                min_evidence_papers=request.min_evidence_papers,
                conversation_history=merged_history,
                follow_up_question=request.follow_up_question,
            )

            self._append_memory(
                user_id,
                request.conversation_id,
                [
                    f"Topic: {request.topic}",
                    f"Follow-up: {request.follow_up_question}" if request.follow_up_question else "",
                    f"Digest summary: {digest.final_summary or digest.topic_overview or digest.summary}",
                ],
            )
            await self._persist_digest(user_id, request, digest)
            return digest
        except Exception as exc:
            logger.error("MCP research digest generation failed: %s", exc)
            return ResearchDigest(
                title=request.topic,
                summary=f"Error generating digest: {str(exc)}",
                topic_overview=f"Error generating digest: {str(exc)}",
                key_findings=[],
                important_papers=[],
                technical_insights=[],
                trends=[],
                limitations=[],
                future_scope=[],
                final_summary="Unable to generate digest due to an internal error.",
                open_problems=[],
                references=[],
                papers_analyzed=0,
                search_iterations=0,
            )
