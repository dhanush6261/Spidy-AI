"""
Spidy AI — Memory Service
Handles CRUD, keyword search, and context building for the memory system.
Supports both short-term (session) and long-term (persistent) memory.
"""
from __future__ import annotations

import logging
import re
from typing import Sequence

from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.memory import Memory
from app.repositories.base import BaseRepository

logger = logging.getLogger(__name__)


class MemoryRepository(BaseRepository[Memory]):
    model = Memory


class MemoryService:
    """
    Service layer for all memory operations.

    Provides:
    - create / update / delete memory items
    - keyword-based semantic-like search
    - context string builder for AI prompt injection
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = MemoryRepository(session)

    # ── CRUD ──────────────────────────────────────────────────────────────────

    async def create_memory(
        self,
        *,
        user_id: str,
        title: str,
        content: str,
        memory_type: str = "long_term",
        category: str = "general",
        profile_id: str | None = None,
        tags: str | None = None,
        importance: int = 5,
    ) -> Memory:
        return await self._repo.create(
            user_id=user_id,
            title=title,
            content=content,
            memory_type=memory_type,
            category=category,
            profile_id=profile_id,
            tags=tags,
            importance=importance,
        )

    async def get_memory(self, memory_id: str, user_id: str) -> Memory | None:
        memory = await self._repo.get_by_id(memory_id)
        if memory and memory.user_id == user_id:
            return memory
        return None

    async def list_memories(
        self,
        user_id: str,
        *,
        profile_id: str | None = None,
        shared_only: bool = False,
        category: str | None = None,
        memory_type: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Sequence[Memory]:
        stmt = select(Memory).where(
            Memory.user_id == user_id,
            Memory.is_deleted == False,  # noqa: E712
        )
        if profile_id:
            stmt = stmt.where(
                or_(Memory.profile_id == profile_id, Memory.profile_id == None)  # noqa: E711
            )
        elif shared_only:
            stmt = stmt.where(Memory.profile_id == None)  # noqa: E711
        if category:
            stmt = stmt.where(Memory.category == category)
        if memory_type:
            stmt = stmt.where(Memory.memory_type == memory_type)

        stmt = stmt.order_by(Memory.importance.desc(), Memory.updated_at.desc())
        stmt = stmt.offset(skip).limit(limit)
        result = await self._session.execute(stmt)
        return result.scalars().all()

    async def update_memory(
        self, memory_id: str, user_id: str, **kwargs
    ) -> Memory | None:
        memory = await self.get_memory(memory_id, user_id)
        if not memory:
            return None
        return await self._repo.update(memory_id, **kwargs)

    async def delete_memory(self, memory_id: str, user_id: str) -> bool:
        memory = await self.get_memory(memory_id, user_id)
        if not memory:
            return False
        return await self._repo.soft_delete(memory_id)

    # ── Search ────────────────────────────────────────────────────────────────

    async def search_memories(
        self,
        user_id: str,
        query: str,
        *,
        profile_id: str | None = None,
        shared_only: bool = False,
        category: str | None = None,
        memory_type: str | None = None,
        limit: int = 10,
    ) -> list[Memory]:
        """
        Keyword-based search across title, content, and tags.
        Scores results by match frequency; importance only boosts matching items.
        """
        candidates = await self.list_memories(
            user_id,
            profile_id=profile_id,
            shared_only=shared_only,
            category=category,
            memory_type=memory_type,
            limit=200,
        )

        query_lower = query.lower().strip()
        query_words = set(re.findall(r"[a-z0-9\u0C00-\u0C7F]+", query_lower))

        def score(mem: Memory) -> float:
            text = f"{mem.title} {mem.content} {mem.tags or ''}".lower()
            word_hits = sum(1 for w in query_words if w in text)
            phrase_hit = 2.0 if query_lower and query_lower in text else 0.0
            if word_hits == 0 and phrase_hit == 0.0:
                return 0.0
            return word_hits + phrase_hit + (mem.importance * 0.1)

        scored = sorted(candidates, key=score, reverse=True)
        return [m for m in scored[:limit] if score(m) > 0]

    # ── Context Builder ────────────────────────────────────────────────────────

    async def build_context(
        self,
        user_id: str,
        query: str,
        *,
        profile_id: str | None = None,
        max_memories: int = 5,
        max_chars: int = 2000,
    ) -> str | None:
        """
        Build a memory context string for AI prompt injection.
        Returns None if no relevant memories are found.
        """
        memories = await self.search_memories(
            user_id,
            query,
            profile_id=profile_id,
            shared_only=(profile_id is None),
            limit=max_memories,
        )
        if not memories:
            return None

        lines: list[str] = []
        total_chars = 0
        for mem in memories:
            entry = f"• [{mem.category}] {mem.title}: {mem.content}"
            if total_chars + len(entry) > max_chars:
                break
            lines.append(entry)
            total_chars += len(entry)

        return "\n".join(lines) if lines else None
