"""
Spidy AI — Profile Router
CRUD for user profiles (Work, Coding, Client, Study, etc.)
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.profile import Profile
from app.models.user import User
from app.routers.auth import get_current_user
from app.schemas.profile import ProfileCreate, ProfileOut, ProfileUpdate

router = APIRouter()
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("", response_model=ProfileOut, status_code=status.HTTP_201_CREATED)
async def create_profile(
    payload: ProfileCreate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Create a new profile for the authenticated user."""
    profile = Profile(user_id=current_user.id, **payload.model_dump())
    db.add(profile)
    await db.flush()
    await db.refresh(profile)
    return ProfileOut.model_validate(profile)


@router.get("", response_model=list[ProfileOut])
async def list_profiles(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """List all profiles belonging to the authenticated user."""
    stmt = (
        select(Profile)
        .where(Profile.user_id == current_user.id, Profile.is_deleted == False)  # noqa: E712
        .order_by(Profile.is_default.desc(), Profile.created_at.asc())
    )
    result = await db.execute(stmt)
    profiles = result.scalars().all()
    return [ProfileOut.model_validate(p) for p in profiles]


@router.get("/{profile_id}", response_model=ProfileOut)
async def get_profile(
    profile_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Fetch a single profile by ID."""
    stmt = select(Profile).where(
        Profile.id == profile_id,
        Profile.user_id == current_user.id,
        Profile.is_deleted == False,  # noqa: E712
    )
    result = await db.execute(stmt)
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return ProfileOut.model_validate(profile)


@router.patch("/{profile_id}", response_model=ProfileOut)
async def update_profile(
    profile_id: str,
    payload: ProfileUpdate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Update an existing profile."""
    stmt = select(Profile).where(
        Profile.id == profile_id,
        Profile.user_id == current_user.id,
        Profile.is_deleted == False,  # noqa: E712
    )
    result = await db.execute(stmt)
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")

    updates = payload.model_dump(exclude_none=True)

    # If setting as default, unset other defaults
    if updates.get("is_default"):
        await db.execute(
            update(Profile)
            .where(Profile.user_id == current_user.id, Profile.id != profile_id)
            .values(is_default=False)
        )

    for key, value in updates.items():
        setattr(profile, key, value)

    await db.flush()
    await db.refresh(profile)
    return ProfileOut.model_validate(profile)


@router.delete("/{profile_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_profile(
    profile_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Soft-delete a profile."""
    stmt = select(Profile).where(
        Profile.id == profile_id,
        Profile.user_id == current_user.id,
        Profile.is_deleted == False,  # noqa: E712
    )
    result = await db.execute(stmt)
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    profile.is_deleted = True
    await db.flush()
