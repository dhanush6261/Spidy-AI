"""Spidy AI — Setting Schemas"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class SettingUpdate(BaseModel):
    theme: str | None = Field(None, pattern="^(dark|light|system)$")
    language: str | None = Field(None, max_length=10)
    default_model: str | None = None
    ai_provider: str | None = None
    openai_api_key: str | None = None
    ollama_url: str | None = None
    notifications_enabled: bool | None = None
    memory_enabled: bool | None = None
    auto_title: bool | None = None


class SettingOut(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    user_id: str
    theme: str
    language: str
    default_model: str
    ai_provider: str
    notifications_enabled: bool
    memory_enabled: bool
    auto_title: bool
    created_at: datetime
    updated_at: datetime
