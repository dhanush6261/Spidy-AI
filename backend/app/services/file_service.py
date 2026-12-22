"""
Spidy AI — File Service
Handles file upload storage, text extraction (PDF, DOCX, XLSX, CSV, TXT),
and AI-powered summarization.
"""
from __future__ import annotations

import asyncio
import csv
import logging
import uuid
from pathlib import Path
from typing import NamedTuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.document import Document
from app.repositories.base import BaseRepository

logger = logging.getLogger(__name__)

ALLOWED_MIME_TYPES: dict[str, str] = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
    "application/vnd.ms-excel": "xlsx",
    "text/csv": "csv",
    "text/plain": "txt",
}

MAX_BYTES = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024


class ExtractionError(Exception):
    """Raised when document text extraction fails."""


def validate_file_magic(file_type: str, header: bytes) -> None:
    """Verify file magic bytes match the declared file_type."""
    if file_type == "pdf" and not header.startswith(b"%PDF-"):
        raise ValueError("Invalid PDF file signature")
    if file_type in ("docx", "xlsx") and not header.startswith((b"PK\x03\x04", b"PK\x05\x06")):
        raise ValueError(f"Invalid {file_type.upper()} archive signature")
    if file_type in ("csv", "txt") and b"\x00" in header:
        raise ValueError(f"Invalid {file_type.upper()} binary content")


class DocumentRepository(BaseRepository[Document]):
    model = Document


class ExtractionResult(NamedTuple):
    text: str
    page_count: int | None
    word_count: int


class FileService:
    """Handles file storage and content extraction for document analysis."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = DocumentRepository(session)

    # ── Upload & Store ────────────────────────────────────────────────────────

    async def save_upload(
        self,
        *,
        user_id: str,
        file_data: bytes,
        original_name: str,
        content_type: str,
    ) -> Document:
        """
        Persist an uploaded file to disk and create a Document record.
        Text extraction and summarization happen in a background task.
        """
        if len(file_data) > MAX_BYTES:
            raise ValueError(
                f"File size {len(file_data) / 1024 / 1024:.1f} MB exceeds "
                f"maximum of {settings.MAX_UPLOAD_SIZE_MB} MB"
            )

        file_type = ALLOWED_MIME_TYPES.get(content_type)
        if not file_type:
            raise ValueError(f"Unsupported file type: {content_type}")

        validate_file_magic(file_type, file_data[:16])

        # Build unique filename using safe allowlisted extension
        uid = str(uuid.uuid4())
        filename = f"{uid}.{file_type}"

        user_dir = settings.uploads_path / user_id
        user_dir.mkdir(parents=True, exist_ok=True)
        dest = user_dir / filename
        dest.write_bytes(file_data)

        doc = await self._repo.create(
            user_id=user_id,
            filename=filename,
            original_name=original_name,
            file_path=str(dest),
            file_type=file_type,
            file_size=len(file_data),
            mime_type=content_type,
            status="pending",
        )
        return doc

    # ── Text Extraction ───────────────────────────────────────────────────────

    @staticmethod
    def extract_text(file_path: str, file_type: str) -> ExtractionResult:
        """
        Extract raw text content from a file based on its type.
        Returns (text, page_count, word_count).
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        if file_type == "pdf":
            return FileService._extract_pdf(path)
        elif file_type == "docx":
            return FileService._extract_docx(path)
        elif file_type == "xlsx":
            return FileService._extract_xlsx(path)
        elif file_type == "csv":
            return FileService._extract_csv(path)
        elif file_type == "txt":
            return FileService._extract_txt(path)
        else:
            raise ValueError(f"Unsupported file type for extraction: {file_type}")

    @staticmethod
    def _extract_pdf(path: Path) -> ExtractionResult:
        try:
            import pdfplumber
            with pdfplumber.open(path) as pdf:
                pages_text = [page.extract_text() or "" for page in pdf.pages]
                text = "\n\n".join(pages_text).strip()
                return ExtractionResult(
                    text=text,
                    page_count=len(pdf.pages),
                    word_count=len(text.split()),
                )
        except Exception as exc:
            logger.exception("PDF extraction failed: %s", exc)
            raise ExtractionError(f"PDF extraction failed: {exc}") from exc

    @staticmethod
    def _extract_docx(path: Path) -> ExtractionResult:
        try:
            from docx import Document as DocxDocument
            doc = DocxDocument(str(path))
            text = "\n".join(para.text for para in doc.paragraphs if para.text.strip())
            return ExtractionResult(text=text, page_count=None, word_count=len(text.split()))
        except Exception as exc:
            logger.exception("DOCX extraction failed: %s", exc)
            raise ExtractionError(f"DOCX extraction failed: {exc}") from exc

    @staticmethod
    def _extract_xlsx(path: Path) -> ExtractionResult:
        try:
            import openpyxl
            wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
            lines: list[str] = []
            for sheet in wb.worksheets:
                lines.append(f"Sheet: {sheet.title}")
                for row in sheet.iter_rows(values_only=True):
                    row_text = "\t".join(str(c) if c is not None else "" for c in row)
                    if row_text.strip():
                        lines.append(row_text)
            text = "\n".join(lines)
            return ExtractionResult(text=text, page_count=len(wb.worksheets), word_count=len(text.split()))
        except Exception as exc:
            logger.exception("XLSX extraction failed: %s", exc)
            raise ExtractionError(f"XLSX extraction failed: {exc}") from exc

    @staticmethod
    def _extract_csv(path: Path) -> ExtractionResult:
        try:
            with open(path, newline="", encoding="utf-8", errors="replace") as f:
                reader = csv.reader(f)
                rows = ["\t".join(row) for row in reader]
            text = "\n".join(rows)
            return ExtractionResult(text=text, page_count=None, word_count=len(text.split()))
        except Exception as exc:
            logger.exception("CSV extraction failed: %s", exc)
            raise ExtractionError(f"CSV extraction failed: {exc}") from exc

    @staticmethod
    def _extract_txt(path: Path) -> ExtractionResult:
        text = path.read_text(encoding="utf-8", errors="replace").strip()
        return ExtractionResult(text=text, page_count=None, word_count=len(text.split()))

    # ── Process Document ──────────────────────────────────────────────────────

    async def process_document(self, document_id: str, ai_service=None) -> Document | None:
        """
        Extract text from a document and generate an AI summary.
        Updates the Document record with extracted content.
        """
        doc = await self._repo.get_by_id(document_id)
        if not doc:
            return None

        await self._repo.update(document_id, status="processing")

        try:
            result = await asyncio.to_thread(self.extract_text, doc.file_path, doc.file_type)

            summary: str | None = None
            if ai_service and result.text:
                summary = await self._summarize_text(ai_service, result.text)

            return await self._repo.update(
                document_id,
                extracted_text=result.text[:50000],  # cap at 50k chars
                summary=summary,
                page_count=result.page_count,
                word_count=result.word_count,
                status="done",
            )
        except Exception as exc:
            logger.exception("Document processing failed for %s: %s", document_id, exc)
            await self._repo.update(document_id, status="failed")
            return None

    @staticmethod
    async def _summarize_text(ai_service, text: str) -> str | None:
        """Summarize short or multi-chunk large documents via map-reduce."""
        chunk_size = 3500
        overlap = 200
        sys_prompt = "You are a document summarizer. Provide a clear, structured summary."

        if len(text) <= 4000:
            try:
                return await ai_service.chat(
                    [{"role": "user", "content": f"Summarize this document concisely:\n\n{text}"}],
                    system_prompt=sys_prompt,
                )
            except Exception as exc:
                logger.warning("Summary generation failed: %s", exc)
                return None

        chunks: list[str] = []
        start = 0
        while start < len(text) and len(chunks) < 6:
            chunks.append(text[start : start + chunk_size])
            start += chunk_size - overlap

        partials: list[str] = []
        for idx, chunk in enumerate(chunks, start=1):
            try:
                part = await ai_service.chat(
                    [{"role": "user", "content": f"Summarize section {idx}/{len(chunks)}:\n\n{chunk}"}],
                    system_prompt=sys_prompt,
                )
                partials.append(part)
            except Exception as exc:
                logger.warning("Chunk %d summary failed: %s", idx, exc)

        if not partials:
            return None
        if len(partials) == 1:
            return partials[0]

        combined = "\n\n".join(partials)[:6000]
        try:
            return await ai_service.chat(
                [{"role": "user", "content": f"Combine these section summaries into one cohesive summary:\n\n{combined}"}],
                system_prompt=sys_prompt,
            )
        except Exception as exc:
            logger.warning("Combined summary failed: %s", exc)
            return "\n\n".join(partials)

    async def list_documents(
        self, user_id: str, skip: int = 0, limit: int = 50
    ) -> list[Document]:
        from sqlalchemy import select
        stmt = (
            select(Document)
            .where(Document.user_id == user_id, Document.is_deleted == False)  # noqa: E712
            .order_by(Document.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_document(self, document_id: str, user_id: str) -> Document | None:
        doc = await self._repo.get_by_id(document_id)
        if doc and doc.user_id == user_id:
            return doc
        return None

    async def delete_document(self, document_id: str, user_id: str) -> bool:
        doc = await self.get_document(document_id, user_id)
        if not doc:
            return False
        # Remove physical file
        try:
            Path(doc.file_path).unlink(missing_ok=True)
        except Exception as exc:
            logger.warning("Failed to delete file %s: %s", doc.file_path, exc)
        return await self._repo.soft_delete(document_id)
