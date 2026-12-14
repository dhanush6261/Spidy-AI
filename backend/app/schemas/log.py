"""Spidy AI — Log Schemas"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class LogOut(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    user_id: str | None
    level: str
    category: str
    action: str
    detail: str | None
    ip_address: str | None
    status_code: int | None
    created_at: datetime
