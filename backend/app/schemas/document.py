"""Spidy AI — Document Schemas"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class DocumentOut(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    user_id: str
    filename: str
    original_name: str
    file_type: str
    file_size: int
    mime_type: str | None
    status: str
    extracted_text: str | None = None
    summary: str | None
    page_count: int | None
    word_count: int | None
    created_at: datetime
    updated_at: datetime
