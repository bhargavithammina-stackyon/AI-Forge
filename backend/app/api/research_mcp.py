import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse

from app.core.security import get_current_user
from app.schemas.research_digest import ResearchDigest, ResearchDigestRequest
from app.services.research_digest_mcp_service import ResearchDigestMCPService

router = APIRouter(prefix="/api/research-mcp", tags=["research-mcp"])
service = ResearchDigestMCPService()
logger = logging.getLogger(__name__)


@router.post("/run", response_model=ResearchDigest)
async def run_research_mcp(
    request: ResearchDigestRequest,
    current_user=Depends(get_current_user),
) -> ResearchDigest:
    logger.info("User %s requesting MCP research digest: %s", current_user.id, request.topic)
    try:
        return await service.generate_digest(request, user_id=str(current_user.id))
    except Exception as exc:
        logger.error("MCP research digest failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/stream")
async def stream_research_mcp(
    request: ResearchDigestRequest,
    current_user=Depends(get_current_user),
):
    logger.info("User %s requesting streaming MCP digest: %s", current_user.id, request.topic)

    async def stream_generator():
        try:
            async for line in service.generate_digest_stream(request, user_id=str(current_user.id)):
                yield line
        except Exception as exc:
            logger.error("MCP stream failed: %s", exc)
            yield f'{{"step":"error","status_message":"Streaming error: {str(exc)}"}}\n'

    return StreamingResponse(
        stream_generator(),
        media_type="application/x-ndjson",
        headers={
            "Transfer-Encoding": "chunked",
            "Cache-Control": "no-cache",
        },
    )


@router.get("/history")
async def research_mcp_history(
    limit: int = Query(default=20, ge=1, le=100),
    current_user=Depends(get_current_user),
):
    rows = await service.get_history(user_id=str(current_user.id), limit=limit)
    return {"items": rows}
