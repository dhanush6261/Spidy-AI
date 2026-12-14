"""
Spidy AI — Profile Model
Each user can have unlimited profiles, each with its own system prompt,
AI model selection, memory settings, and chat history.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.chat import Chat
    from app.models.memory import Memory


class Profile(BaseModel):
    __tablename__ = "profiles"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    system_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    model: Mapped[str] = mapped_column(String(100), default="qwen2.5-coder:7b", nullable=False)
    ai_provider: Mapped[str] = mapped_column(String(50), default="ollama", nullable=False)
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    memory_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    avatar_emoji: Mapped[str] = mapped_column(String(10), default="🤖", nullable=False)
    temperature: Mapped[float] = mapped_column(default=0.7, nullable=False)
    max_tokens: Mapped[int] = mapped_column(default=2048, nullable=False)

    # ── Relationships ────────────────────────────────────────────────────────
    user: Mapped[User] = relationship("User", back_populates="profiles")
    chats: Mapped[list[Chat]] = relationship(
        "Chat", back_populates="profile", cascade="all, delete-orphan"
    )
    memories: Mapped[list[Memory]] = relationship(
        "Memory", back_populates="profile", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Profile id={self.id} name={self.name!r} user_id={self.user_id!r}>"
