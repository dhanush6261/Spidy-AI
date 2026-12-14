"""
Spidy AI — Base Model Mixin
Provides UUID primary key, timestamps, and soft-delete for all models.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(tz=timezone.utc)


class TimestampMixin:
    """Adds created_at and updated_at columns."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class SoftDeleteMixin:
    """Adds is_deleted flag for soft-delete support."""

    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)


class UUIDMixin:
    """Adds UUID primary key."""

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True
    )


class BaseModel(UUIDMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Abstract base model combining UUID, timestamps, and soft-delete."""

    __abstract__ = True
