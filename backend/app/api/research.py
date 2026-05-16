import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.core.security import get_current_user
from app.schemas.research_digest import (
    ResearchDigest,
    ResearchDigestRequest,
)
from app.services.research_digest_service import ResearchDigestService

router = APIRouter(prefix="/api/research", tags=["research"])
service = ResearchDigestService()
logger = logging.getLogger(__name__)


@router.post("/digest", response_model=ResearchDigest)
async def generate_research_digest(
    request: ResearchDigestRequest,
    current_user=Depends(get_current_user),
) -> ResearchDigest:
    """
    Generate a structured research digest for a given topic.

    Returns the complete digest immediately (non-streaming).
    """
    logger.info(f"User {current_user.id} requesting research digest for: {request.topic}")

    try:
        digest = await service.generate_digest(request, user_id=str(current_user.id))
        return digest
    except Exception as exc:
        logger.error(f"Research digest generation failed: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/digest/stream")
async def generate_research_digest_stream(
    request: ResearchDigestRequest,
    current_user=Depends(get_current_user),
):
    """
    Generate a research digest with real-time streaming progress.

    Streams JSON-serialized ResearchDigestProgress objects, one per line.
    """
    logger.info(
        f"User {current_user.id} requesting streaming research digest for: {request.topic}"
    )

    async def stream_generator():
        try:
            async for line in service.generate_digest_stream(
                request,
                user_id=str(current_user.id),
            ):
                yield line
        except Exception as exc:
            logger.error(f"Streaming failed: {exc}")
            yield f'{{"step":"error","status_message":"Streaming error: {str(exc)}"}}\n'

    return StreamingResponse(
        stream_generator(),
        media_type="application/x-ndjson",
        headers={
            "Transfer-Encoding": "chunked",
            "Cache-Control": "no-cache",
        },
    )
