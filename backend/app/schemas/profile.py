"""Spidy AI — Profile Schemas"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ProfileCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = Field(None, max_length=500)
    system_prompt: str | None = None
    model: str = "gpt-3.5-turbo"
    ai_provider: str = "openai"
    language: str = "en"
    memory_enabled: bool = True
    avatar_emoji: str = "🤖"
    temperature: float = Field(0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(2048, ge=256, le=8192)


class ProfileUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    system_prompt: str | None = None
    model: str | None = None
    ai_provider: str | None = None
    language: str | None = None
    memory_enabled: bool | None = None
    avatar_emoji: str | None = None
    temperature: float | None = Field(None, ge=0.0, le=2.0)
    max_tokens: int | None = Field(None, ge=256, le=8192)
    is_default: bool | None = None


class ProfileOut(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    user_id: str
    name: str
    description: str | None
    system_prompt: str | None
    model: str
    ai_provider: str
    language: str
    memory_enabled: bool
    is_default: bool
    avatar_emoji: str
    temperature: float
    max_tokens: int
    created_at: datetime
    updated_at: datetime
