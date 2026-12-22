"""
Spidy AI — Settings Router
Get and update per-user application settings.
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings as app_settings
from app.core.database import get_db
from app.core.security import encrypt_secret
from app.models.setting import Setting
from app.models.user import User
from app.routers.auth import get_current_user
from app.schemas.setting import SettingOut, SettingUpdate

router = APIRouter()
CurrentUser = Annotated[User, Depends(get_current_user)]


def _default_setting(user_id: str) -> Setting:
    default_model = (
        app_settings.DEFAULT_OLLAMA_MODEL
        if app_settings.AI_PROVIDER == "ollama"
        else app_settings.DEFAULT_AI_MODEL
    )
    return Setting(
        user_id=user_id,
        ai_provider=app_settings.AI_PROVIDER,
        default_model=default_model,
        ollama_url=app_settings.OLLAMA_BASE_URL,
    )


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
        setting = _default_setting(current_user.id)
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
        setting = _default_setting(current_user.id)
        db.add(setting)
        await db.flush()

    updates = payload.model_dump(exclude_none=True)
    if "openai_api_key" in updates:
        raw_key = updates["openai_api_key"].strip()
        if not raw_key:
            updates.pop("openai_api_key")
        else:
            updates["openai_api_key"] = encrypt_secret(raw_key)

    for key, value in updates.items():
        setattr(setting, key, value)

    await db.flush()
    await db.refresh(setting)
    return SettingOut.model_validate(setting)
