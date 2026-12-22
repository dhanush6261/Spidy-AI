"""Spidy AI — Setting Schemas"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, model_validator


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
    ollama_url: str | None = None
    has_openai_api_key: bool = False
    notifications_enabled: bool
    memory_enabled: bool
    auto_title: bool
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="before")
    @classmethod
    def _mask_api_key(cls, data):
        if hasattr(data, "__dict__"):
            has_key = bool(getattr(data, "openai_api_key", None))
            return {
                "id": data.id,
                "user_id": data.user_id,
                "theme": data.theme,
                "language": data.language,
                "default_model": data.default_model,
                "ai_provider": data.ai_provider,
                "ollama_url": data.ollama_url,
                "has_openai_api_key": has_key,
                "notifications_enabled": data.notifications_enabled,
                "memory_enabled": data.memory_enabled,
                "auto_title": data.auto_title,
                "created_at": data.created_at,
                "updated_at": data.updated_at,
            }
        return data
