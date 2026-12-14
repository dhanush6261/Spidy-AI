"""
Spidy AI — Log Model
Records system activity for monitoring and audit purposes.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.user import User


class Log(BaseModel):
    __tablename__ = "logs"

    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # info | warning | error | debug
    level: Mapped[str] = mapped_column(String(20), default="info", nullable=False, index=True)
    # auth | chat | memory | file | task | system
    category: Mapped[str] = mapped_column(String(50), default="system", nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(200), nullable=False)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(50), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # ── Relationships ────────────────────────────────────────────────────────
    user: Mapped[User | None] = relationship("User", back_populates="logs")

    def __repr__(self) -> str:
        return f"<Log id={self.id} level={self.level!r} action={self.action!r}>"
