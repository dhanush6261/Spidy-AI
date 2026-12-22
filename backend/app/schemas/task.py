"""Spidy AI — Task Schemas"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


TaskStatus = Literal["todo", "in_progress", "done", "failed"]
TaskType = Literal["manual", "proposal", "resume", "invoice", "meeting_notes", "email", "blog", "linkedin"]
AutomationType = Literal["proposal", "resume", "invoice", "meeting_notes", "email", "blog", "linkedin"]


class AutomationGenerateRequest(BaseModel):
    task_type: AutomationType
    params: dict[str, Any] = Field(default_factory=dict)
    title: str | None = Field(None, max_length=500)


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    description: str | None = None
    task_type: TaskType = "manual"
    priority: int = Field(3, ge=1, le=5)


class TaskUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=500)
    description: str | None = None
    status: TaskStatus | None = None
    result: str | None = None
    priority: int | None = Field(None, ge=1, le=5)


class TaskOut(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    user_id: str
    title: str
    description: str | None
    status: str
    task_type: str
    result: str | None
    priority: int
    created_at: datetime
    updated_at: datetime
