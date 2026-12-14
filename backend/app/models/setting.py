"""
Spidy AI — Setting Model
Per-user application settings and AI configuration.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.user import User


class Setting(BaseModel):
    __tablename__ = "settings"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    # Theme: dark | light | system
    theme: Mapped[str] = mapped_column(String(20), default="dark", nullable=False)
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    default_model: Mapped[str] = mapped_column(String(100), default="qwen2.5-coder:7b", nullable=False)
    ai_provider: Mapped[str] = mapped_column(String(50), default="ollama", nullable=False)
    openai_api_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    ollama_url: Mapped[str | None] = mapped_column(String(500), default="http://localhost:11434", nullable=True)
    notifications_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    memory_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    auto_title: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # JSON string for extra custom settings
    custom: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ── Relationships ────────────────────────────────────────────────────────
    user: Mapped[User] = relationship("User", back_populates="setting")

    def __repr__(self) -> str:
        return f"<Setting user_id={self.user_id!r} theme={self.theme!r}>"
