import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from starlette.requests import Request

from app.core.security import get_current_user
from app.schemas.auth import AuthUser
from app.schemas.thread import (
    FileUploadResponse,
    MessageResponse,
    PDFIndexRequest,
    SendMessageRequest,
    SendMessageResponse,
    ThreadCreateRequest,
    ThreadResponse,
    ThreadUpdateRequest,
)
from app.services.chat_service import chat_service
from app.services.file_service import file_service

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
        attachments = [a.model_dump() for a in payload.attachments] if payload.attachments else []
        return await chat_service.send_message(
            user_id=user.id,
            email=user.email,
            thread_id=thread_id,
            message=payload.message,
            attachments=attachments,
            rag_filters=payload.rag_filters,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Chat request failed: {exc}") from exc


@router.post("/api/threads/{thread_id}/messages/stream")
async def send_message_to_thread_stream(
    thread_id: str,
    payload: SendMessageRequest,
    user: AuthUser = Depends(get_current_user),
):
    """Stream assistant output as SSE chunks and finish with persisted message payload."""

    async def event_stream():
        try:
            attachments = [a.model_dump() for a in payload.attachments] if payload.attachments else []
            async for event in chat_service.stream_message_events(
                user_id=user.id,
                email=user.email,
                thread_id=thread_id,
                message=payload.message,
                attachments=attachments,
                rag_filters=payload.rag_filters,
            ):
                yield f"event: {event['event']}\ndata: {json.dumps(event['data'])}\n\n"
        except Exception as exc:
            yield f"event: error\ndata: {json.dumps({'detail': str(exc)})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.post("/api/chat", response_model=SendMessageResponse)
async def chat_compat(
    payload: SendMessageRequest,
    user: AuthUser = Depends(get_current_user),
) -> SendMessageResponse:
    try:
        attachments = [a.model_dump() for a in payload.attachments] if payload.attachments else []
        return await chat_service.send_message(
            user_id=user.id,
            email=user.email,
            thread_id=None,
            message=payload.message,
            attachments=attachments,
            rag_filters=payload.rag_filters,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Chat request failed: {exc}") from exc


@router.post("/api/threads/{thread_id}/pdf/reindex")
async def reindex_pdf_in_thread(
    thread_id: str,
    payload: PDFIndexRequest,
    user: AuthUser = Depends(get_current_user),
) -> dict:
    """Reindex PDFs passed in attachments for the selected thread."""
    try:
        _ = await chat_service.get_messages(user_id=user.id, thread_id=thread_id)
        if not payload.attachments:
            raise ValueError("attachments are required")
        results = []
        for attachment in payload.attachments:
            if attachment.file_type == "pdf":
                results.append(await chat_service.reindex_pdf(thread_id=thread_id, attachment=attachment.model_dump()))
        return {"success": True, "results": results}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to reindex PDFs: {exc}") from exc


@router.delete("/api/threads/{thread_id}/pdf/{file_id}")
async def remove_pdf_index_from_thread(
    thread_id: str,
    file_id: str,
    user: AuthUser = Depends(get_current_user),
) -> dict:
    """Delete vectors for one indexed PDF in a thread."""
    try:
        _ = await chat_service.get_messages(user_id=user.id, thread_id=thread_id)
        return await chat_service.remove_pdf_index(thread_id=thread_id, file_id=file_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to remove PDF index: {exc}") from exc


@router.post("/api/files/upload", response_model=FileUploadResponse)
async def upload_file(
    request: Request,
    user: AuthUser = Depends(get_current_user),
) -> FileUploadResponse:
    """Upload a file attachment. Returns file metadata."""
    try:
        # Check if multipart/form-data
        if not request.headers.get("content-type", "").startswith("multipart/form-data"):
            raise ValueError("Content-Type must be multipart/form-data")

        # Parse multipart form data manually
        form = await request.form()
        file = form.get("file")
        
        if not file:
            raise ValueError("No file provided")

        # Read file content
        file_content = await file.read()
        filename = file.filename or "file"

        # Save file and get metadata
        attachment_info = await file_service.save_file(filename, file_content)
        if not attachment_info:
            raise ValueError("Failed to save file")

        return FileUploadResponse(**attachment_info)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"File upload failed: {exc}") from exc


@router.get("/api/files/{file_id}")
async def download_file(file_id: str):
    """Download a file attachment by ID."""
    from fastapi.responses import Response
    
    try:
        file_data = await file_service.get_file(file_id)
        if not file_data:
            raise HTTPException(status_code=404, detail="File not found")

        file_content, mime_type = file_data
        return Response(content=file_content, media_type=mime_type)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"File download failed: {exc}") from exc


@router.get("/api/security/malware-scan-status")
async def malware_scan_status(user: AuthUser = Depends(get_current_user)) -> dict:
    """Check ClamAV scanner connectivity and configuration status."""
    _ = user
    try:
        return file_service.get_malware_scanner_status()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to read malware scanner status: {exc}") from exc
