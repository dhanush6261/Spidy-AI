"""
Spidy AI — Chat Router
Full streaming chat with memory injection, profile-aware AI model routing,
auto-titling, and conversation history management.
"""
from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import set_committed_value

from app.core.database import get_db
from app.models.profile import Profile
from app.models.user import User
from app.repositories.chat_repo import ChatRepository
from app.routers.auth import get_current_user
from app.schemas.chat import (
    ChatCreate,
    ChatListOut,
    ChatOut,
    MessageOut,
    SendMessageRequest,
)
from app.services.ai_service import AIService
from app.services.memory_service import MemoryService

logger = logging.getLogger(__name__)
router = APIRouter()
CurrentUser = Annotated[User, Depends(get_current_user)]


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _get_profile(db: AsyncSession, profile_id: str, user_id: str) -> Profile | None:
    from sqlalchemy import select
    from app.models.profile import Profile as ProfileModel
    stmt = select(ProfileModel).where(
        ProfileModel.id == profile_id,
        ProfileModel.user_id == user_id,
        ProfileModel.is_deleted == False,  # noqa: E712
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


def _build_ai_service(profile: Profile | None, user_setting=None) -> AIService:
    """Instantiate AIService from profile preferences or user settings."""
    if profile:
        return AIService(
            provider=profile.ai_provider,
            model=profile.model,
            temperature=profile.temperature,
            max_tokens=profile.max_tokens,
            api_key=getattr(user_setting, "openai_api_key", None),
        )
    return AIService(
        api_key=getattr(user_setting, "openai_api_key", None) if user_setting else None,
    )


# ── Chat CRUD ─────────────────────────────────────────────────────────────────

@router.post("", response_model=ChatOut, status_code=status.HTTP_201_CREATED)
async def create_chat(
    payload: ChatCreate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Create a new empty chat session."""
    repo = ChatRepository(db)
    chat = await repo.create(
        user_id=current_user.id,
        title=payload.title,
        profile_id=payload.profile_id,
        model=payload.model,
    )
    set_committed_value(chat, "messages", [])
    return ChatOut.model_validate(chat)


@router.get("", response_model=list[ChatListOut])
async def list_chats(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    profile_id: str | None = None,
    skip: int = 0,
    limit: int = 50,
):
    """List all chats for the authenticated user."""
    repo = ChatRepository(db)
    chats = await repo.get_user_chats(
        current_user.id, profile_id=profile_id, skip=skip, limit=limit
    )
    return [ChatListOut.model_validate(c) for c in chats]


@router.get("/{chat_id}", response_model=ChatOut)
async def get_chat(
    chat_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Fetch a single chat with all its messages."""
    repo = ChatRepository(db)
    chat = await repo.get_with_messages(chat_id, current_user.id)
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
    return ChatOut.model_validate(chat)


@router.delete("/{chat_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chat(
    chat_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Soft-delete a chat session."""
    repo = ChatRepository(db)
    chat = await repo.get_with_messages(chat_id, current_user.id)
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
    await repo.soft_delete(chat_id)


# ── Send Message (Streaming) ──────────────────────────────────────────────────

@router.post("/{chat_id}/send")
async def send_message(
    chat_id: str,
    payload: SendMessageRequest,
    current_user: CurrentUser,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """
    Send a user message and receive a streaming AI response.

    Returns Server-Sent Events (text/event-stream) when stream=True.
    """
    repo = ChatRepository(db)
    chat = await repo.get_with_messages(chat_id, current_user.id)
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")

    # Resolve profile
    profile: Profile | None = None
    pid = payload.profile_id or chat.profile_id
    if pid:
        profile = await _get_profile(db, pid, current_user.id)

    # Resolve user setting (for custom API key)
    from sqlalchemy import select as sa_select
    from app.models.setting import Setting
    setting_result = await db.execute(
        sa_select(Setting).where(Setting.user_id == current_user.id)
    )
    user_setting = setting_result.scalar_one_or_none()

    # Build conversation history
    history = [
        {"role": msg.role, "content": msg.content}
        for msg in chat.messages
        if not msg.is_error
    ]

    # Memory context injection
    mem_service = MemoryService(db)
    system_prompt = profile.system_prompt if profile else None
    memory_context: str | None = None

    mem_enabled = (
        profile.memory_enabled if profile else
        (user_setting.memory_enabled if user_setting else True)
    )
    if mem_enabled:
        memory_context = await mem_service.build_context(
            current_user.id, payload.content, profile_id=pid
        )

    ai = _build_ai_service(profile, user_setting)

    # ── Streaming response ────────────────────────────────────────────────────
    if payload.stream:
        async def event_generator():
            collected: list[str] = []
            try:
                async for chunk in ai.stream_chat(
                    [*history, {"role": "user", "content": payload.content}],
                    system_prompt=system_prompt,
                    memory_context=memory_context,
                    user_message=payload.content,
                ):
                    collected.append(chunk)
                    yield f"data: {chunk}\n\n"
            except Exception as exc:
                logger.exception("Streaming error: %s", exc)
                yield f"data: ⚠️ Error: {exc}\n\n"
            finally:
                yield "data: [DONE]\n\n"

            # Persist messages in background after stream ends
            full_response = "".join(collected)
            background_tasks.add_task(
                _persist_exchange,
                db_url=str(db.get_bind().url) if hasattr(db.get_bind(), 'url') else None,
                chat_id=chat_id,
                user_content=payload.content,
                assistant_content=full_response,
                model=ai.model,
            )

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            },
        )

    # ── Non-streaming response ────────────────────────────────────────────────
    response_text = await ai.chat(
        [*history, {"role": "user", "content": payload.content}],
        system_prompt=system_prompt,
        memory_context=memory_context,
        user_message=payload.content,
    )

    # Save user message
    await repo.add_message(
        chat_id=chat_id,
        role="user",
        content=payload.content,
        model=ai.model,
    )
    # Save assistant message
    assistant_msg = await repo.add_message(
        chat_id=chat_id,
        role="assistant",
        content=response_text,
        model=ai.model,
    )

    # Auto-title on first message
    if len(chat.messages) == 0:
        background_tasks.add_task(_auto_title, repo, chat_id, ai, payload.content)

    return MessageOut.model_validate(assistant_msg)


async def _persist_exchange(
    db_url: str | None,
    chat_id: str,
    user_content: str,
    assistant_content: str,
    model: str,
) -> None:
    """Background task: persist both messages after streaming completes."""
    from app.core.database import get_db_context
    async with get_db_context() as db:
        repo = ChatRepository(db)
        await repo.add_message(chat_id=chat_id, role="user", content=user_content, model=model)
        await repo.add_message(chat_id=chat_id, role="assistant", content=assistant_content, model=model)


async def _auto_title(
    repo: ChatRepository,
    chat_id: str,
    ai: AIService,
    first_message: str,
) -> None:
    """Background task: generate and save auto-title for a new chat."""
    try:
        title = await ai.generate_title(first_message)
        await repo.update(chat_id, title=title)
        await repo._session.commit()
    except Exception as exc:
        logger.warning("Auto-title failed: %s", exc)
