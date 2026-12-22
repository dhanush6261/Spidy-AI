"""
Spidy AI — Files Router
File upload, list, retrieve, and delete endpoints with background processing.
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.user import User
from app.routers.auth import get_current_user
from app.schemas.document import DocumentOut
from app.services.ai_service import AIService
from app.services.file_service import ALLOWED_MIME_TYPES, MAX_BYTES, FileService

router = APIRouter()
CurrentUser = Annotated[User, Depends(get_current_user)]


async def _read_upload_bounded(file: UploadFile, max_bytes: int) -> bytes:
    """Read an uploaded file in chunks, aborting immediately if max_bytes is exceeded."""
    chunks: list[bytes] = []
    total = 0
    chunk_size = 64 * 1024
    while True:
        chunk = await file.read(chunk_size)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail=f"File exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB",
            )
        chunks.append(chunk)
    return b"".join(chunks)


@router.post("/upload", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_file(
    current_user: CurrentUser,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    file: UploadFile = File(...),
):
    """
    Upload a file (PDF, DOCX, XLSX, CSV, TXT).
    Text extraction and summarization run in the background.
    """
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type. Allowed: {', '.join(ALLOWED_MIME_TYPES.keys())}",
        )

    file_data = await _read_upload_bounded(file, MAX_BYTES)
    service = FileService(db)

    try:
        doc = await service.save_upload(
            user_id=current_user.id,
            file_data=file_data,
            original_name=file.filename or "upload",
            content_type=file.content_type,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(exc))

    # Process in background
    doc_id = doc.id
    from app.routers.logs import write_log
    await write_log(db, user_id=current_user.id, category="file", action="file_uploaded", detail=doc.original_name, status_code=201)
    background_tasks.add_task(_process_document_bg, doc_id, current_user.id)

    return DocumentOut.model_validate(doc)


async def _process_document_bg(document_id: str, user_id: str) -> None:
    """Background task: run text extraction and summarization."""
    from sqlalchemy import select
    from app.core.database import get_db_context
    from app.models.setting import Setting

    async with get_db_context() as db:
        setting_res = await db.execute(select(Setting).where(Setting.user_id == user_id))
        user_setting = setting_res.scalar_one_or_none()
        service = FileService(db)
        ai = AIService.from_user_context(setting=user_setting)
        await service.process_document(document_id, ai_service=ai)


@router.get("", response_model=list[DocumentOut])
async def list_documents(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = 50,
):
    """List all documents uploaded by the authenticated user."""
    service = FileService(db)
    docs = await service.list_documents(current_user.id, skip=skip, limit=limit)
    return [DocumentOut.model_validate(d) for d in docs]


@router.get("/{document_id}", response_model=DocumentOut)
async def get_document(
    document_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Fetch document metadata and summary."""
    service = FileService(db)
    doc = await service.get_document(document_id, current_user.id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return DocumentOut.model_validate(doc)


@router.get("/{document_id}/download")
async def download_document(
    document_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Download the original file."""
    service = FileService(db)
    doc = await service.get_document(document_id, current_user.id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return FileResponse(
        path=doc.file_path,
        filename=doc.original_name,
        media_type=doc.mime_type or "application/octet-stream",
    )


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Delete a document and its physical file."""
    service = FileService(db)
    deleted = await service.delete_document(document_id, current_user.id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
