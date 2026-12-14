"""
Spidy AI — Generic Base Repository
Implements CRUD operations on any SQLAlchemy model, with soft-delete support.
"""
from __future__ import annotations

from typing import Any, Generic, Sequence, Type, TypeVar

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.base import BaseModel

ModelT = TypeVar("ModelT", bound=BaseModel)


class BaseRepository(Generic[ModelT]):
    """
    Generic async repository providing standard CRUD operations.

    Sub-class it and pass the concrete SQLAlchemy model type:

        class UserRepository(BaseRepository[User]):
            model = User
    """

    model: Type[ModelT]

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ── Create ───────────────────────────────────────────────────────────────
    async def create(self, **kwargs: Any) -> ModelT:
        """Instantiate, persist, and return a new model instance."""
        instance = self.model(**kwargs)
        self._session.add(instance)
        await self._session.flush()
        await self._session.refresh(instance)
        return instance

    # ── Read ─────────────────────────────────────────────────────────────────
    async def get_by_id(self, record_id: str) -> ModelT | None:
        """Fetch a single record by primary key, respecting soft-delete."""
        stmt = select(self.model).where(
            self.model.id == record_id,
            self.model.is_deleted == False,  # noqa: E712
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        *,
        skip: int = 0,
        limit: int = 100,
        **filters: Any,
    ) -> Sequence[ModelT]:
        """Fetch multiple records with optional keyword filters and pagination."""
        stmt = select(self.model).where(self.model.is_deleted == False)  # noqa: E712
        for attr, value in filters.items():
            if value is not None:
                stmt = stmt.where(getattr(self.model, attr) == value)
        stmt = stmt.offset(skip).limit(limit)
        result = await self._session.execute(stmt)
        return result.scalars().all()

    # ── Update ───────────────────────────────────────────────────────────────
    async def update(self, record_id: str, **kwargs: Any) -> ModelT | None:
        """Update fields by primary key and return the refreshed instance."""
        # Remove None values — callers pass only fields they intend to change
        updates = {k: v for k, v in kwargs.items() if v is not None}
        if not updates:
            return await self.get_by_id(record_id)

        stmt = (
            update(self.model)
            .where(self.model.id == record_id, self.model.is_deleted == False)  # noqa: E712
            .values(**updates)
            .returning(self.model)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    # ── Soft Delete ───────────────────────────────────────────────────────────
    async def soft_delete(self, record_id: str) -> bool:
        """Mark a record as deleted without removing it from the database."""
        stmt = (
            update(self.model)
            .where(self.model.id == record_id, self.model.is_deleted == False)  # noqa: E712
            .values(is_deleted=True)
        )
        result = await self._session.execute(stmt)
        return result.rowcount > 0

    # ── Hard Delete ───────────────────────────────────────────────────────────
    async def hard_delete(self, record_id: str) -> bool:
        """Permanently remove a record from the database."""
        instance = await self.get_by_id(record_id)
        if not instance:
            return False
        await self._session.delete(instance)
        return True

    # ── Count ────────────────────────────────────────────────────────────────
    async def count(self, **filters: Any) -> int:
        from sqlalchemy import func
        stmt = select(func.count()).select_from(self.model).where(
            self.model.is_deleted == False  # noqa: E712
        )
        for attr, value in filters.items():
            if value is not None:
                stmt = stmt.where(getattr(self.model, attr) == value)
        result = await self._session.execute(stmt)
        return result.scalar_one()
