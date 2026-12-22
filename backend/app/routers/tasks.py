"""
Spidy AI — Tasks Router
CRUD and automation generation endpoints.
"""
from __future__ import annotations

import logging
import re
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.task import Task
from app.models.user import User
from app.routers.auth import get_current_user
from app.schemas.task import AutomationGenerateRequest, TaskCreate, TaskOut, TaskUpdate
from app.services.ai_service import AIService, AIServiceError
from app.services.automation_service import AutomationService
from app.services.export_service import export_markdown_to_docx

router = APIRouter()
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Create a manual task."""
    task = Task(user_id=current_user.id, **payload.model_dump())
    db.add(task)
    await db.flush()
    await db.refresh(task)
    from app.routers.logs import write_log
    await write_log(db, user_id=current_user.id, category="task", action="created", detail=task.task_type, status_code=201)
    return TaskOut.model_validate(task)


@router.post("/generate", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def generate_automation(
    payload: AutomationGenerateRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """
    Generate AI automation output (proposal, resume, invoice, etc.).
    """
    task_type = payload.task_type
    params = payload.params
    title = payload.title or f"AI {task_type.replace('_', ' ').title()}"

    from app.models.setting import Setting
    setting_res = await db.execute(select(Setting).where(Setting.user_id == current_user.id))
    user_setting = setting_res.scalar_one_or_none()
    ai = AIService.from_user_context(setting=user_setting)
    automation = AutomationService(ai)

    try:
        result = await automation.generate(task_type, params)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except AIServiceError as exc:
        failed_task = Task(
            user_id=current_user.id,
            title=title,
            task_type=task_type,
            result=str(exc),
            status="failed",
        )
        db.add(failed_task)
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        )
    except Exception:
        logging.getLogger(__name__).exception("Automation generation failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Generation failed. Please try again later.",
        )

    task = Task(
        user_id=current_user.id,
        title=title,
        task_type=task_type,
        result=result.content,
        status="done",
    )
    db.add(task)
    await db.flush()
    await db.refresh(task)
    from app.routers.logs import write_log
    await write_log(db, user_id=current_user.id, category="task", action="created", detail=task.task_type, status_code=201)
    return TaskOut.model_validate(task)


@router.get("", response_model=list[TaskOut])
async def list_tasks(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    status_filter: str | None = None,
    skip: int = 0,
    limit: int = 50,
):
    """List all tasks for the authenticated user."""
    stmt = select(Task).where(
        Task.user_id == current_user.id, Task.is_deleted == False  # noqa: E712
    )
    if status_filter:
        stmt = stmt.where(Task.status == status_filter)
    stmt = stmt.order_by(Task.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(stmt)
    tasks = result.scalars().all()
    return [TaskOut.model_validate(t) for t in tasks]


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(
    task_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Fetch a single task."""
    stmt = select(Task).where(
        Task.id == task_id, Task.user_id == current_user.id, Task.is_deleted == False  # noqa: E712
    )
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return TaskOut.model_validate(task)


@router.patch("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: str,
    payload: TaskUpdate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Update a task's status, result, or other fields."""
    stmt = select(Task).where(
        Task.id == task_id, Task.user_id == current_user.id, Task.is_deleted == False  # noqa: E712
    )
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    for key, value in payload.model_dump(exclude_none=True).items():
        setattr(task, key, value)

    await db.flush()
    await db.refresh(task)
    return TaskOut.model_validate(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Soft-delete a task."""
    stmt = select(Task).where(
        Task.id == task_id, Task.user_id == current_user.id, Task.is_deleted == False  # noqa: E712
    )
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    task.is_deleted = True
    await db.flush()


@router.get("/{task_id}/export")
async def export_task(
    task_id: str,
    current_user: CurrentUser,
    format: Literal["docx"] = Query("docx"),
    db: AsyncSession = Depends(get_db),
):
    """Export a generated AI task result as a formatted Microsoft Word (.docx) file."""
    stmt = select(Task).where(
        Task.id == task_id,
        Task.user_id == current_user.id,
        Task.is_deleted == False,  # noqa: E712
    )
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    if not task.result:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Task has no content to export")

    safe_name = re.sub(r"[^a-zA-Z0-9._-]+", "_", task.title).strip("_") or task.task_type
    if format == "docx":
        docx_bytes = export_markdown_to_docx(
            task.title,
            task.result,
            task_type=task.task_type,
        )
        return Response(
            content=docx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={
                "Content-Disposition": f'attachment; filename="{safe_name}.docx"',
            },
        )
