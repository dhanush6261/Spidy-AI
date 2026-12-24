"""
Spidy AI — Chat Router
Full streaming chat with memory injection, profile-aware AI model routing,
auto-titling, and conversation history management.
"""
from __future__ import annotations

import json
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
from app.services.ai_service import AIService, AIServiceError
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
    """Instantiate AIService from profile preferences and user settings."""
    return AIService.from_user_context(profile=profile, setting=user_setting)


# ── Chat CRUD ─────────────────────────────────────────────────────────────────

@router.post("", response_model=ChatOut, status_code=status.HTTP_201_CREATED)
async def create_chat(
    payload: ChatCreate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Create a new empty chat session."""
    if payload.profile_id is not None:
        profile = await _get_profile(db, payload.profile_id, current_user.id)
        if not profile:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")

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

    # Build bounded conversation history (last 20 non-error messages)
    history = [
        {"role": msg.role, "content": msg.content}
        for msg in chat.messages
        if not msg.is_error
    ][-20:]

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
    should_auto_title = (
        (len(chat.messages) == 0 or chat.title == "New Conversation")
        and (user_setting.auto_title if user_setting else True)
        and len(payload.content.strip()) > 4
    )

    # ── Streaming response ────────────────────────────────────────────────────
    if payload.stream:
        async def event_generator():
            collected: list[str] = []
            had_error = False
            error_text: str | None = None
            try:
                async for chunk in ai.stream_chat(
                    [*history, {"role": "user", "content": payload.content}],
                    system_prompt=system_prompt,
                    memory_context=memory_context,
                    user_message=payload.content,
                ):
                    collected.append(chunk)
                    yield f"data: {json.dumps({'delta': chunk})}\n\n"
            except AIServiceError as exc:
                had_error = True
                error_text = str(exc)
                yield f"data: {json.dumps({'error': error_text})}\n\n"
            except Exception as exc:
                had_error = True
                logger.exception("Streaming error: %s", exc)
                error_text = f"⚠️ Error: {exc}"
                yield f"data: {json.dumps({'error': error_text})}\n\n"
            finally:
                full_response = error_text if had_error and error_text else "".join(collected)
                if full_response or had_error:
                    await _persist_exchange(
                        chat_id=chat_id,
                        user_content=payload.content,
                        assistant_content=full_response or "⚠️ Empty response",
                        model=ai.model,
                        is_error=had_error,
                    )
                if should_auto_title and not had_error:
                    await _auto_title_bg(chat_id, ai, payload.content)
                yield "data: [DONE]\n\n"

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            },
        )

    # ── Non-streaming response ────────────────────────────────────────────────
    is_error = False
    try:
        response_text = await ai.chat(
            [*history, {"role": "user", "content": payload.content}],
            system_prompt=system_prompt,
            memory_context=memory_context,
            user_message=payload.content,
        )
    except AIServiceError as exc:
        is_error = True
        response_text = str(exc)

    user_tokens = max(1, len(payload.content.split()))
    assistant_tokens = max(1, len(response_text.split())) if not is_error else 0

    # Save user message
    await repo.add_message(
        chat_id=chat_id,
        role="user",
        content=payload.content,
        tokens=user_tokens,
        model=ai.model,
    )
    # Save assistant message
    assistant_msg = await repo.add_message(
        chat_id=chat_id,
        role="assistant",
        content=response_text,
        tokens=assistant_tokens,
        model=ai.model,
        is_error=is_error,
    )
    await repo.update_chat_tokens(chat_id, user_tokens + assistant_tokens)

    # Auto-title on first message (using standalone DB context)
    if should_auto_title and not is_error:
        background_tasks.add_task(_auto_title_bg, chat_id, ai, payload.content)

    return MessageOut.model_validate(assistant_msg)


async def _persist_exchange(
    *,
    chat_id: str,
    user_content: str,
    assistant_content: str,
    model: str,
    is_error: bool = False,
) -> None:
    """Persist user + assistant exchange in an isolated DB session."""
    from app.core.database import get_db_context

    user_tokens = max(1, len(user_content.split()))
    assistant_tokens = max(1, len(assistant_content.split())) if not is_error else 0
    async with get_db_context() as db:
        repo = ChatRepository(db)
        await repo.add_message(
            chat_id=chat_id, role="user", content=user_content, tokens=user_tokens, model=model
        )
        await repo.add_message(
            chat_id=chat_id,
            role="assistant",
            content=assistant_content,
            tokens=assistant_tokens,
            model=model,
            is_error=is_error,
        )
        await repo.update_chat_tokens(chat_id, user_tokens + assistant_tokens)


async def _auto_title_bg(
    chat_id: str,
    ai: AIService,
    first_message: str,
) -> None:
    """Generate and save auto-title in an isolated DB session."""
    from app.core.database import get_db_context

    try:
        title = await ai.generate_title(first_message)
        async with get_db_context() as db:
            repo = ChatRepository(db)
            await repo.update(chat_id, title=title)
    except Exception as exc:
        logger.warning("Auto-title failed: %s", exc)
