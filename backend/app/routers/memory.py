"""
Spidy AI — Memory Router
CRUD and search endpoints for user memory items.
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.profile import Profile
from app.models.user import User
from app.routers.auth import get_current_user
from app.schemas.memory import MemoryCreate, MemoryOut, MemorySearchRequest, MemoryUpdate
from app.services.memory_service import MemoryService

router = APIRouter()
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("", response_model=MemoryOut, status_code=status.HTTP_201_CREATED)
async def create_memory(
    payload: MemoryCreate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Create a new memory item."""
    if payload.profile_id is not None:
        stmt = select(Profile.id).where(
            Profile.id == payload.profile_id,
            Profile.user_id == current_user.id,
            Profile.is_deleted == False,  # noqa: E712
        )
        res = await db.execute(stmt)
        if res.scalar_one_or_none() is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")

    service = MemoryService(db)
    memory = await service.create_memory(
        user_id=current_user.id,
        **payload.model_dump(),
    )
    return MemoryOut.model_validate(memory)


@router.get("", response_model=list[MemoryOut])
async def list_memories(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    profile_id: str | None = None,
    category: str | None = None,
    memory_type: str | None = None,
    skip: int = 0,
    limit: int = 50,
):
    """List memories with optional filtering."""
    service = MemoryService(db)
    memories = await service.list_memories(
        current_user.id,
        profile_id=profile_id,
        category=category,
        memory_type=memory_type,
        skip=skip,
        limit=limit,
    )
    return [MemoryOut.model_validate(m) for m in memories]


@router.post("/search", response_model=list[MemoryOut])
async def search_memories(
    payload: MemorySearchRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Keyword-search memories by title, content, and tags."""
    service = MemoryService(db)
    results = await service.search_memories(
        current_user.id,
        payload.query,
        profile_id=payload.profile_id,
        category=payload.category,
        memory_type=payload.memory_type,
        limit=payload.limit,
    )
    return [MemoryOut.model_validate(m) for m in results]


@router.get("/{memory_id}", response_model=MemoryOut)
async def get_memory(
    memory_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Fetch a single memory item."""
    service = MemoryService(db)
    memory = await service.get_memory(memory_id, current_user.id)
    if not memory:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found")
    return MemoryOut.model_validate(memory)


@router.patch("/{memory_id}", response_model=MemoryOut)
async def update_memory(
    memory_id: str,
    payload: MemoryUpdate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Update a memory item."""
    service = MemoryService(db)
    updated = await service.update_memory(
        memory_id, current_user.id, **payload.model_dump(exclude_none=True)
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found")
    return MemoryOut.model_validate(updated)


@router.delete("/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_memory(
    memory_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Soft-delete a memory item."""
    service = MemoryService(db)
    deleted = await service.delete_memory(memory_id, current_user.id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found")
