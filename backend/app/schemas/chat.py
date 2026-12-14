"""Spidy AI — Chat & Message Schemas"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class MessageCreate(BaseModel):
    role: Literal["user", "assistant", "system"] = "user"
    content: str = Field(..., min_length=1)


class MessageOut(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    chat_id: str
    role: str
    content: str
    tokens: int
    model: str | None
    is_error: bool
    created_at: datetime


class ChatCreate(BaseModel):
    title: str = "New Conversation"
    profile_id: str | None = None
    model: str | None = None


class ChatOut(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    user_id: str
    profile_id: str | None
    title: str
    model: str | None
    total_tokens: int
    created_at: datetime
    updated_at: datetime
    messages: list[MessageOut] = []


class ChatListOut(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    user_id: str
    profile_id: str | None
    title: str
    model: str | None
    total_tokens: int
    created_at: datetime
    updated_at: datetime


class SendMessageRequest(BaseModel):
    """Payload for POST /api/chat/{chat_id}/send"""
    content: str = Field(..., min_length=1, max_length=32000)
    profile_id: str | None = None
    stream: bool = True
