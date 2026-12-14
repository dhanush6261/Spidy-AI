"""
Spidy AI — Task Model
Tracks user tasks and automation job results.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.user import User


class Task(BaseModel):
    __tablename__ = "tasks"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    # todo | in_progress | done | failed
    status: Mapped[str] = mapped_column(String(20), default="todo", nullable=False, index=True)
    # manual | proposal | resume | invoice | meeting_notes | email | blog | linkedin
    task_type: Mapped[str] = mapped_column(String(50), default="manual", nullable=False)
    result: Mapped[str | None] = mapped_column(Text, nullable=True)
    priority: Mapped[int] = mapped_column(default=3, nullable=False)  # 1-5

    # ── Relationships ────────────────────────────────────────────────────────
    user: Mapped[User] = relationship("User", back_populates="tasks")

    def __repr__(self) -> str:
        return f"<Task id={self.id} title={self.title!r} status={self.status!r}>"
