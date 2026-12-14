"""
Spidy AI — Memory Model
Stores user long-term and short-term memories linked to profiles.
Supports category-based filtering and keyword search.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.profile import Profile


class Memory(BaseModel):
    __tablename__ = "memories"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    profile_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=True, index=True
    )
    # short_term | long_term
    memory_type: Mapped[str] = mapped_column(
        String(20), default="long_term", nullable=False, index=True
    )
    # personal | work | coding | client | study | general
    category: Mapped[str] = mapped_column(
        String(50), default="general", nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    # JSON array of tags stored as comma-separated string
    tags: Mapped[str | None] = mapped_column(Text, nullable=True)
    importance: Mapped[int] = mapped_column(default=5, nullable=False)   # 1-10

    # ── Relationships ────────────────────────────────────────────────────────
    user: Mapped[User] = relationship("User", back_populates="memories")
    profile: Mapped[Profile | None] = relationship("Profile", back_populates="memories")

    def __repr__(self) -> str:
        return f"<Memory id={self.id} title={self.title!r} type={self.memory_type!r}>"
