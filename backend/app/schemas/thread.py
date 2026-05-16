from datetime import datetime

from pydantic import BaseModel, Field


class AttachmentInfo(BaseModel):
    """File attachment metadata"""
    file_id: str
    file_name: str
    file_type: str  # image, video, code, table, formula
    file_url: str
    file_size: int  # bytes


class CitationInfo(BaseModel):
    """Citation generated from retrieved RAG chunks."""
    source_id: str
    file_id: str | None = None
    file_name: str | None = None
    chunk_index: int | None = None
    page_number: int | None = None
    score: float | None = None
    text: str


class ThreadCreateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=255)


class ThreadUpdateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)


class ThreadResponse(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime


class MessageResponse(BaseModel):
    id: str
    thread_id: str
    role: str
    content: str
    created_at: datetime
    attachments: list[AttachmentInfo] = []
    citations: list[CitationInfo] = []


class SendMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    attachments: list[AttachmentInfo] = []
    rag_filters: dict[str, str | int | float | bool] | None = None


class PDFIndexRequest(BaseModel):
    attachments: list[AttachmentInfo] = []


class SendMessageResponse(BaseModel):
    thread_id: str
    model: str
    user_message: MessageResponse
    assistant_message: MessageResponse


class FileUploadResponse(BaseModel):
    """Response from file upload endpoint"""
    file_id: str
    file_name: str
    file_type: str
    file_url: str
    file_size: int
    upload_time: datetime
