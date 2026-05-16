import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.core.security import get_current_user
from app.schemas.auth import AuthUser
from app.schemas.sql_assistant import SQLAskRequest, SQLAskResponse, SQLConnectionCreateRequest, SQLConnectionResponse
from app.services.sql_assistant_service import sql_assistant_service

router = APIRouter()


@router.get("/api/sql/connections", response_model=list[SQLConnectionResponse])
async def get_sql_connections(user: AuthUser = Depends(get_current_user)) -> list[SQLConnectionResponse]:
    try:
        return await sql_assistant_service.get_connections(user.id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Failed to list SQL connections") from exc


@router.post("/api/sql/connections", response_model=SQLConnectionResponse)
async def create_sql_connection(
    payload: SQLConnectionCreateRequest,
    user: AuthUser = Depends(get_current_user),
) -> SQLConnectionResponse:
    try:
        return await sql_assistant_service.create_connection(user.id, payload)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Failed to create SQL connection") from exc


@router.delete("/api/sql/connections/{connection_id}")
async def delete_connection(connection_id: str, user: AuthUser = Depends(get_current_user)) -> dict:
    try:
        deleted = await sql_assistant_service.remove_connection(user.id, connection_id)
        if not deleted:
            raise ValueError("Connection not found")
        return {"success": True}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Failed to delete SQL connection") from exc


@router.post("/api/sql/query", response_model=SQLAskResponse)
async def ask_sql_question(payload: SQLAskRequest, user: AuthUser = Depends(get_current_user)) -> SQLAskResponse:
    try:
        return await sql_assistant_service.ask_question(
            user_id=user.id,
            connection_id=payload.connection_id,
            question=payload.question,
            max_rows=payload.max_rows,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="SQL question failed") from exc


@router.post("/api/sql/query/stream")
async def ask_sql_question_stream(payload: SQLAskRequest, user: AuthUser = Depends(get_current_user)):
    async def event_stream():
        try:
            async for event in sql_assistant_service.stream_question_events(
                user_id=user.id,
                connection_id=payload.connection_id,
                question=payload.question,
                max_rows=payload.max_rows,
            ):
                yield f"event: {event['event']}\\ndata: {json.dumps(event['data'])}\\n\\n"
        except Exception as exc:
            yield f"event: error\\ndata: {json.dumps({'detail': str(exc)})}\\n\\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
