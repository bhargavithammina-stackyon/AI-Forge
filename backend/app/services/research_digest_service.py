import json
import logging
from collections import defaultdict
from typing import AsyncGenerator

from langgraph.types import StreamWriter

from app.ai.research_digest_graph import ResearchDigestGraph
from app.schemas.research_digest import (
    ResearchDigest,
    ResearchDigestProgress,
    ResearchDigestRequest,
)

logger = logging.getLogger(__name__)


class ResearchDigestService:
    """Service for orchestrating research digest generation with streaming."""

    def __init__(self):
        self.graph = ResearchDigestGraph()
        self._conversation_memory: dict[str, list[str]] = defaultdict(list)

    @staticmethod
    def _memory_key(user_id: str, conversation_id: str | None) -> str:
        return f"{user_id}:{conversation_id or 'default'}"

    def _get_memory(self, user_id: str, conversation_id: str | None) -> list[str]:
        return list(self._conversation_memory[self._memory_key(user_id, conversation_id)])

    def _append_memory(self, user_id: str, conversation_id: str | None, turns: list[str]) -> None:
        key = self._memory_key(user_id, conversation_id)
        self._conversation_memory[key].extend([t for t in turns if t and t.strip()])
        # Keep memory bounded to avoid unbounded growth.
        self._conversation_memory[key] = self._conversation_memory[key][-30:]

    async def generate_digest_stream(
        self, request: ResearchDigestRequest, user_id: str = "anonymous"
    ) -> AsyncGenerator[str, None]:
        """
        Generate research digest with streaming progress updates.

        Yields JSON-serialized ResearchDigestProgress objects, one per line.
        """

        async def write_progress(progress: ResearchDigestProgress) -> None:
            """Write progress update as JSON line."""
            json_line = progress.model_dump_json()
            yield json_line + "\n"

        # Create a wrapper to collect writes
        written_items = []

        async def stream_writer(item):
            written_items.append(item)
            yield item

        logger.info(f"Starting research digest generation for topic: {request.topic}")

        prior_memory = self._get_memory(user_id, request.conversation_id)
        merged_history = [
            *prior_memory,
            *request.conversation_history,
        ]

        try:
            # Run the graph with progress streaming
            class SimpleStreamWriter:
                def __init__(self):
                    self.items = []

                def __call__(self, item):
                    self.items.append(item)

            writer = SimpleStreamWriter()

            # Run async workflow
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

            # Yield all collected progress updates
            for item in writer.items:
                if isinstance(item, ResearchDigestProgress):
                    yield item.model_dump_json() + "\n"

            # Yield final complete message
            final_progress = ResearchDigestProgress(
                step="complete",
                current_iteration=digest.search_iterations,
                papers_found=digest.papers_analyzed,
                status_message="Research digest completed successfully!",
                digest=digest,
            )
            yield final_progress.model_dump_json() + "\n"

            logger.info("Research digest generation completed")

        except Exception as exc:
            logger.error(f"Error generating research digest: {exc}")
            error_progress = ResearchDigestProgress(
                step="error",
                current_iteration=0,
                papers_found=0,
                status_message=f"Error: {str(exc)}",
            )
            yield error_progress.model_dump_json() + "\n"

    async def generate_digest(
        self, request: ResearchDigestRequest, user_id: str = "anonymous"
    ) -> ResearchDigest:
        """Generate research digest without streaming (simplified)."""
        logger.info(f"Generating research digest for topic: {request.topic}")

        try:
            prior_memory = self._get_memory(user_id, request.conversation_id)
            merged_history = [
                *prior_memory,
                *request.conversation_history,
            ]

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
            return digest
        except Exception as exc:
            logger.error(f"Research digest generation failed: {exc}")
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
