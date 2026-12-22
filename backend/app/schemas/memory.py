"""Spidy AI — Memory Schemas"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


MemoryType = Literal["short_term", "long_term"]
MemoryCategory = Literal["personal", "work", "coding", "client", "study", "general"]


class MemoryCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    content: str = Field(..., min_length=1)
    memory_type: MemoryType = "long_term"
    category: MemoryCategory = "general"
    profile_id: str | None = None
    tags: str | None = None
    importance: int = Field(5, ge=1, le=10)


class MemoryUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=500)
    content: str | None = None
    memory_type: MemoryType | None = None
    category: MemoryCategory | None = None
    tags: str | None = None
    importance: int | None = Field(None, ge=1, le=10)


class MemoryOut(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    user_id: str
    profile_id: str | None
    memory_type: str
    category: str
    title: str
    content: str
    tags: str | None
    importance: int
    created_at: datetime
    updated_at: datetime


class MemorySearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    profile_id: str | None = None
    category: str | None = None
    memory_type: str | None = None
    limit: int = Field(10, ge=1, le=50)
