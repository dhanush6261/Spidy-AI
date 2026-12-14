"""
Spidy AI — Logs Router
System log retrieval for admin monitoring and debugging.
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.log import Log
from app.models.user import User
from app.routers.auth import get_current_user
from app.schemas.log import LogOut

router = APIRouter()
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.get("", response_model=list[LogOut])
async def get_logs(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    level: str | None = None,
    category: str | None = None,
    skip: int = 0,
    limit: int = 100,
):
    """
    Retrieve logs for the authenticated user.
    Admins can see all logs; regular users see only their own.
    """
    stmt = select(Log)

    if not current_user.is_admin:
        stmt = stmt.where(Log.user_id == current_user.id)

    if level:
        stmt = stmt.where(Log.level == level)
    if category:
        stmt = stmt.where(Log.category == category)

    stmt = stmt.order_by(Log.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(stmt)
    logs = result.scalars().all()
    return [LogOut.model_validate(log) for log in logs]


async def write_log(
    db: AsyncSession,
    *,
    user_id: str | None = None,
    level: str = "info",
    category: str = "system",
    action: str,
    detail: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
    status_code: int | None = None,
) -> None:
    """Helper function to write a log entry from any service or router."""
    log = Log(
        user_id=user_id,
        level=level,
        category=category,
        action=action,
        detail=detail,
        ip_address=ip_address,
        user_agent=user_agent,
        status_code=status_code,
    )
    db.add(log)
    await db.flush()
