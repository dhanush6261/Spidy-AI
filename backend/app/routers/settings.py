"""
Spidy AI — Settings Router
Get and update per-user application settings.
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.setting import Setting
from app.models.user import User
from app.routers.auth import get_current_user
from app.schemas.setting import SettingOut, SettingUpdate

router = APIRouter()
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.get("", response_model=SettingOut)
async def get_settings(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve the authenticated user's settings."""
    stmt = select(Setting).where(Setting.user_id == current_user.id)
    result = await db.execute(stmt)
    setting = result.scalar_one_or_none()

    if not setting:
        # Auto-create default settings
        setting = Setting(
            user_id=current_user.id,
            ai_provider="ollama",
            default_model="qwen2.5-coder:7b",
            ollama_url="http://localhost:11434",
        )
        db.add(setting)
        await db.flush()
        await db.refresh(setting)

    return SettingOut.model_validate(setting)


@router.patch("", response_model=SettingOut)
async def update_settings(
    payload: SettingUpdate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Update the authenticated user's settings."""
    stmt = select(Setting).where(Setting.user_id == current_user.id)
    result = await db.execute(stmt)
    setting = result.scalar_one_or_none()

    if not setting:
        setting = Setting(
            user_id=current_user.id,
            ai_provider="ollama",
            default_model="qwen2.5-coder:7b",
            ollama_url="http://localhost:11434",
        )
        db.add(setting)
        await db.flush()

    for key, value in payload.model_dump(exclude_none=True).items():
        setattr(setting, key, value)

    await db.flush()
    await db.refresh(setting)
    return SettingOut.model_validate(setting)
