"""
Spidy AI — Admin Portal Router
Dedicated admin authentication, access approval requests, platform analytics,
user management (suspend/activate/promote/delete), and global audit logs.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import verify_password
from app.models.chat import Chat, Message
from app.models.document import Document
from app.models.log import Log
from app.models.memory import Memory
from app.models.task import Task
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.routers.auth import (
    CurrentAdmin,
    _apply_configured_admin_role,
    _bump_token_version,
    _issue_token_pair,
)
from app.schemas.auth import TokenResponse, UserLogin

router = APIRouter()


class AdminAccessRequestPayload(BaseModel):
    email: EmailStr
    password: str


class AdminUserUpdatePayload(BaseModel):
    is_active: bool | None = None
    is_admin: bool | None = None
    admin_action: Literal["approve", "reject"] | None = None


class AdminUserOut(BaseModel):
    id: str
    name: str
    email: str
    phone_number: str | None = None
    is_active: bool
    is_verified: bool
    is_admin: bool
    admin_request_status: str
    created_at: datetime
    chats_count: int = 0
    documents_count: int = 0
    tasks_count: int = 0
    memories_count: int = 0


# ── Admin Auth & Access Requests ──────────────────────────────────────────────

@router.post("/login", response_model=TokenResponse)
async def admin_login(payload: UserLogin, db: AsyncSession = Depends(get_db)):
    """Dedicated Admin Portal login — rejects non-admin accounts with 403."""
    repo = UserRepository(db)
    user = await repo.get_by_email(payload.email)
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is suspended",
        )
    await _apply_configured_admin_role(db, user)
    if not user.is_admin:
        from app.routers.logs import write_log

        await write_log(
            db,
            user_id=user.id,
            level="warning",
            category="admin",
            action="unauthorized_admin_login",
            detail=user.email,
            status_code=403,
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required. Submit an Admin Access Request first.",
        )

    from app.routers.logs import write_log

    await write_log(
        db,
        user_id=user.id,
        category="admin",
        action="admin_login",
        detail=user.email,
        status_code=200,
    )
    return await _issue_token_pair(db, user)


@router.post("/request-access", status_code=status.HTTP_200_OK)
async def request_admin_access(
    payload: AdminAccessRequestPayload,
    db: AsyncSession = Depends(get_db),
):
    """Allow a verified account to submit an Admin Approval Request."""
    repo = UserRepository(db)
    user = await repo.get_by_email(payload.email)
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if user.is_admin:
        return {"message": "This account already has admin privileges.", "status": "approved"}

    user.admin_request_status = "pending"
    await db.flush()
    from app.routers.logs import write_log

    await write_log(
        db,
        user_id=user.id,
        category="admin",
        action="admin_access_requested",
        detail=user.email,
        status_code=200,
    )
    return {"message": "Admin access request submitted. Waiting for approval.", "status": "pending"}


# ── Platform Analytics ────────────────────────────────────────────────────────

@router.get("/analytics")
async def get_admin_analytics(
    current_admin: CurrentAdmin,
    db: AsyncSession = Depends(get_db),
):
    """Aggregate platform-wide KPIs and breakdowns for the Admin Dashboard."""
    total_users = (await db.execute(select(func.count(User.id)).where(User.is_deleted == False))).scalar_one()  # noqa: E712
    active_users = (await db.execute(select(func.count(User.id)).where(User.is_deleted == False, User.is_active == True))).scalar_one()  # noqa: E712
    verified_users = (await db.execute(select(func.count(User.id)).where(User.is_deleted == False, User.is_verified == True))).scalar_one()  # noqa: E712
    admin_users = (await db.execute(select(func.count(User.id)).where(User.is_deleted == False, User.is_admin == True))).scalar_one()  # noqa: E712
    pending_approvals = (await db.execute(select(func.count(User.id)).where(User.is_deleted == False, User.admin_request_status == "pending"))).scalar_one()  # noqa: E712

    total_chats = (await db.execute(select(func.count(Chat.id)).where(Chat.is_deleted == False))).scalar_one()  # noqa: E712
    total_messages = (await db.execute(select(func.count(Message.id)).where(Message.is_deleted == False))).scalar_one()  # noqa: E712
    total_memories = (await db.execute(select(func.count(Memory.id)).where(Memory.is_deleted == False))).scalar_one()  # noqa: E712

    doc_rows = (
        await db.execute(
            select(Document.file_type, func.count(Document.id), func.coalesce(func.sum(Document.file_size), 0))
            .where(Document.is_deleted == False)  # noqa: E712
            .group_by(Document.file_type)
        )
    ).all()
    docs_by_type = {ft: cnt for ft, cnt, _ in doc_rows}
    total_documents = sum(cnt for _, cnt, _ in doc_rows)
    total_storage_bytes = sum(int(sz or 0) for _, _, sz in doc_rows)

    task_rows = (
        await db.execute(
            select(Task.status, func.count(Task.id))
            .where(Task.is_deleted == False)  # noqa: E712
            .group_by(Task.status)
        )
    ).all()
    tasks_by_status = {st: cnt for st, cnt in task_rows}
    total_tasks = sum(tasks_by_status.values())

    recent_users = (
        await db.execute(
            select(User)
            .where(User.is_deleted == False)  # noqa: E712
            .order_by(User.created_at.desc())
            .limit(5)
        )
    ).scalars().all()

    return {
        "kpis": {
            "total_users": total_users,
            "active_users": active_users,
            "suspended_users": total_users - active_users,
            "verified_users": verified_users,
            "admin_users": admin_users,
            "pending_approvals": pending_approvals,
            "total_chats": total_chats,
            "total_messages": total_messages,
            "total_documents": total_documents,
            "total_storage_bytes": total_storage_bytes,
            "total_tasks": total_tasks,
            "total_memories": total_memories,
        },
        "tasks_by_status": tasks_by_status,
        "documents_by_type": docs_by_type,
        "recent_users": [
            {
                "id": u.id,
                "name": u.name,
                "email": u.email,
                "is_admin": u.is_admin,
                "is_active": u.is_active,
                "admin_request_status": u.admin_request_status,
                "created_at": u.created_at,
            }
            for u in recent_users
        ],
    }


# ── User Management & Approval Queue ──────────────────────────────────────────

async def _counts_map(db: AsyncSession, model_cls) -> dict[str, int]:
    rows = (
        await db.execute(
            select(model_cls.user_id, func.count(model_cls.id))
            .where(model_cls.is_deleted == False)  # noqa: E712
            .group_by(model_cls.user_id)
        )
    ).all()
    return {uid: int(cnt) for uid, cnt in rows}


@router.get("/users", response_model=list[AdminUserOut])
async def list_admin_users(
    current_admin: CurrentAdmin,
    q: str | None = Query(None, max_length=100),
    filter_by: Literal["all", "pending_admin", "admins", "suspended"] = Query("all"),
    db: AsyncSession = Depends(get_db),
):
    """List all users with activity counts and approval status."""
    stmt = select(User).where(User.is_deleted == False)  # noqa: E712
    if filter_by == "pending_admin":
        stmt = stmt.where(User.admin_request_status == "pending")
    elif filter_by == "admins":
        stmt = stmt.where(User.is_admin == True)  # noqa: E712
    elif filter_by == "suspended":
        stmt = stmt.where(User.is_active == False)  # noqa: E712

    if q and q.strip():
        needle = f"%{q.strip().lower()}%"
        stmt = stmt.where(
            func.lower(User.email).like(needle) | func.lower(User.name).like(needle)
        )

    users = (await db.execute(stmt.order_by(User.created_at.desc()).limit(200))).scalars().all()
    chats_map = await _counts_map(db, Chat)
    docs_map = await _counts_map(db, Document)
    tasks_map = await _counts_map(db, Task)
    mem_map = await _counts_map(db, Memory)

    return [
        AdminUserOut(
            id=u.id,
            name=u.name,
            email=u.email,
            phone_number=u.phone_number,
            is_active=u.is_active,
            is_verified=u.is_verified,
            is_admin=u.is_admin,
            admin_request_status=u.admin_request_status,
            created_at=u.created_at,
            chats_count=chats_map.get(u.id, 0),
            documents_count=docs_map.get(u.id, 0),
            tasks_count=tasks_map.get(u.id, 0),
            memories_count=mem_map.get(u.id, 0),
        )
        for u in users
    ]


@router.patch("/users/{user_id}", response_model=AdminUserOut)
async def update_admin_user(
    user_id: str,
    payload: AdminUserUpdatePayload,
    current_admin: CurrentAdmin,
    db: AsyncSession = Depends(get_db),
):
    """Approve/reject admin requests, suspend/activate users, or toggle admin role."""
    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if user.id == current_admin.id and (payload.is_active is False or payload.is_admin is False):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot suspend or demote your own admin account",
        )

    if payload.admin_action == "approve":
        user.is_admin = True
        user.admin_request_status = "approved"
    elif payload.admin_action == "reject":
        user.admin_request_status = "rejected"

    if payload.is_active is not None:
        user.is_active = payload.is_active
        if not payload.is_active:
            await _bump_token_version(db, user.id)

    if payload.is_admin is not None:
        user.is_admin = payload.is_admin
        user.admin_request_status = "approved" if payload.is_admin else "none"
        if not payload.is_admin:
            await _bump_token_version(db, user.id)

    await db.flush()
    await db.refresh(user)

    from app.routers.logs import write_log

    await write_log(
        db,
        user_id=current_admin.id,
        category="admin",
        action="admin_user_updated",
        detail=f"{user.email} (active={user.is_active}, admin={user.is_admin}, req={user.admin_request_status})",
        status_code=200,
    )

    return AdminUserOut(
        id=user.id,
        name=user.name,
        email=user.email,
        phone_number=user.phone_number,
        is_active=user.is_active,
        is_verified=user.is_verified,
        is_admin=user.is_admin,
        admin_request_status=user.admin_request_status,
        created_at=user.created_at,
    )


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_admin_user(
    user_id: str,
    current_admin: CurrentAdmin,
    db: AsyncSession = Depends(get_db),
):
    """Soft-delete a user account and immediately revoke all active sessions."""
    if user_id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete your own admin account",
        )
    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    user.is_deleted = True
    user.is_active = False
    await _bump_token_version(db, user.id)
    await db.flush()

    from app.routers.logs import write_log

    await write_log(
        db,
        user_id=current_admin.id,
        category="admin",
        action="admin_user_deleted",
        detail=user.email,
        status_code=204,
    )


# ── System Audit Logs ─────────────────────────────────────────────────────────

@router.get("/logs")
async def get_admin_audit_logs(
    current_admin: CurrentAdmin,
    category: str | None = Query(None),
    level: str | None = Query(None),
    limit: int = Query(100, ge=1, le=300),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve global security and activity audit logs across all users."""
    stmt = select(Log).where(Log.is_deleted == False)  # noqa: E712
    if category:
        stmt = stmt.where(Log.category == category)
    if level:
        stmt = stmt.where(Log.level == level)

    rows = (await db.execute(stmt.order_by(Log.created_at.desc()).limit(limit))).scalars().all()
    return [
        {
            "id": r.id,
            "user_id": r.user_id,
            "level": r.level,
            "category": r.category,
            "action": r.action,
            "detail": r.detail,
            "status_code": r.status_code,
            "created_at": r.created_at,
        }
        for r in rows
    ]
