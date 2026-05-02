from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user
from app.schemas.auth import AuthUser
from app.schemas.thread import MessageResponse, SendMessageRequest, SendMessageResponse, ThreadCreateRequest, ThreadResponse, ThreadUpdateRequest
from app.services.chat_service import chat_service

router = APIRouter()


@router.get("/api/auth/me", response_model=AuthUser)
async def me(user: AuthUser = Depends(get_current_user)) -> AuthUser:
    return user


@router.get("/api/threads", response_model=list[ThreadResponse])
async def get_threads(user: AuthUser = Depends(get_current_user)) -> list[ThreadResponse]:
    try:
        return await chat_service.get_threads(user_id=user.id, email=user.email)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load threads: {exc}") from exc


@router.post("/api/threads", response_model=ThreadResponse)
async def create_new_thread(
    payload: ThreadCreateRequest,
    user: AuthUser = Depends(get_current_user),
) -> ThreadResponse:
    try:
        return await chat_service.create_thread(user_id=user.id, email=user.email, title=payload.title)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to create thread: {exc}") from exc


@router.put("/api/threads/{thread_id}", response_model=ThreadResponse)
async def update_thread(
    thread_id: str,
    payload: ThreadUpdateRequest,
    user: AuthUser = Depends(get_current_user),
) -> ThreadResponse:
    try:
        return await chat_service.update_thread_title(user_id=user.id, thread_id=thread_id, title=payload.title)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to update thread: {exc}") from exc


@router.delete("/api/threads/{thread_id}")
async def delete_thread(
    thread_id: str,
    user: AuthUser = Depends(get_current_user),
) -> dict:
    try:
        return await chat_service.delete_thread(user_id=user.id, thread_id=thread_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to delete thread: {exc}") from exc


@router.get("/api/threads/{thread_id}/messages", response_model=list[MessageResponse])
async def get_thread_messages(thread_id: str, user: AuthUser = Depends(get_current_user)) -> list[MessageResponse]:
    try:
        return await chat_service.get_messages(user_id=user.id, thread_id=thread_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load messages: {exc}") from exc


@router.post("/api/threads/{thread_id}/messages", response_model=SendMessageResponse)
async def send_message_to_thread(
    thread_id: str,
    payload: SendMessageRequest,
    user: AuthUser = Depends(get_current_user),
) -> SendMessageResponse:
    try:
        return await chat_service.send_message(user_id=user.id, email=user.email, thread_id=thread_id, message=payload.message)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Chat request failed: {exc}") from exc


@router.post("/api/chat", response_model=SendMessageResponse)
async def chat_compat(
    payload: SendMessageRequest,
    user: AuthUser = Depends(get_current_user),
) -> SendMessageResponse:
    try:
        return await chat_service.send_message(user_id=user.id, email=user.email, thread_id=None, message=payload.message)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Chat request failed: {exc}") from exc
