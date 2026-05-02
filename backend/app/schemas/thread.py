from datetime import datetime

from pydantic import BaseModel, Field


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


class SendMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)


class SendMessageResponse(BaseModel):
    thread_id: str
    model: str
    user_message: MessageResponse
    assistant_message: MessageResponse
