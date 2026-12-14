"""
Spidy AI — Chat Repository
Provides chat-specific database queries beyond basic CRUD.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat import Chat, Message
from app.repositories.base import BaseRepository


class ChatRepository(BaseRepository[Chat]):
    model = Chat

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def get_with_messages(self, chat_id: str, user_id: str) -> Chat | None:
        """Fetch a chat with all its messages eagerly loaded."""
        stmt = (
            select(Chat)
            .options(selectinload(Chat.messages))
            .where(
                Chat.id == chat_id,
                Chat.user_id == user_id,
                Chat.is_deleted == False,  # noqa: E712
            )
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_chats(
        self, user_id: str, profile_id: str | None = None,
        skip: int = 0, limit: int = 50
    ) -> list[Chat]:
        """Fetch all chats for a user, optionally filtered by profile."""
        stmt = (
            select(Chat)
            .where(Chat.user_id == user_id, Chat.is_deleted == False)  # noqa: E712
        )
        if profile_id:
            stmt = stmt.where(Chat.profile_id == profile_id)
        stmt = stmt.order_by(Chat.updated_at.desc()).offset(skip).limit(limit)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def add_message(
        self,
        *,
        chat_id: str,
        role: str,
        content: str,
        tokens: int = 0,
        model: str | None = None,
        is_error: bool = False,
    ) -> Message:
        """Append a new message to a chat session."""
        message = Message(
            chat_id=chat_id,
            role=role,
            content=content,
            tokens=tokens,
            model=model,
            is_error=is_error,
        )
        self._session.add(message)
        await self._session.flush()
        await self._session.refresh(message)
        return message

    async def update_chat_tokens(self, chat_id: str, additional_tokens: int) -> None:
        """Increment the total_tokens counter for a chat."""
        from sqlalchemy import update as sa_update
        stmt = (
            sa_update(Chat)
            .where(Chat.id == chat_id)
            .values(total_tokens=Chat.total_tokens + additional_tokens)
        )
        await self._session.execute(stmt)
