"""
PR 2, PR 3 & PR 4 Automated Acceptance Tests
Covers:
- Word-boundary language & intent detection (no substring hijacking)
- JSON-encoded SSE streaming, AI error marking (is_error=True), token counting
- Profile memory isolation & zero-match importance filtering
- User Settings wiring into AIService
- File magic-byte validation, corrupt extraction -> failed, authenticated download
- Safe AutomationService template rendering with braces in user input
"""
from __future__ import annotations

import io
import json
import os
import tempfile
import uuid
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

_TEST_DB = Path(tempfile.gettempdir()) / f"spidy_suite_{uuid.uuid4().hex}.db"
os.environ.setdefault("DATABASE_URL", f"sqlite+aiosqlite:///{_TEST_DB.as_posix()}")
os.environ.setdefault("SECRET_KEY", "test-only-secret-key-at-least-32-chars-long!")
os.environ.setdefault("ENVIRONMENT", "development")

from app.core.database import create_all_tables, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.ai_service import AIService, AIServiceError  # noqa: E402
from app.services.automation_service import AutomationService  # noqa: E402
from app.utils.language import Intent, detect_language  # noqa: E402


@pytest_asyncio.fixture(scope="module", autouse=True)
async def setup_suite_db():
    await create_all_tables()
    yield
    await engine.dispose()
    _TEST_DB.unlink(missing_ok=True)


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
        yield c


async def _register_user(client: AsyncClient, name: str = "Tester") -> tuple[str, dict]:
    res = await client.post(
        "/api/auth/register",
        json={
            "name": name,
            "email": f"u_{uuid.uuid4().hex[:8]}@example.com",
            "password": "Password123",
        },
    )
    assert res.status_code == 201
    data = res.json()
    return data["access_token"], data["user"]


# ── PR 2 Tests: Language, SSE Streaming & Error Marking ──────────────────────

def test_language_intent_does_not_hijack_common_english_words():
    for prompt in [
        "Explain how this architecture works",
        "Which database should I choose",
        "Review my security configuration",
        "How do you support async streaming",
    ]:
        res = detect_language(prompt)
        assert res.intent != Intent.GREETING, f"False GREETING on: {prompt}"
        assert res.intent != Intent.THANKS, f"False THANKS on: {prompt}"

    assert detect_language("hello").intent == Intent.GREETING
    assert detect_language("thank you").intent == Intent.THANKS
    assert detect_language("bye").intent == Intent.FAREWELL


@pytest.mark.asyncio
async def test_streaming_json_sse_and_error_persistence(client: AsyncClient):
    token, _ = await _register_user(client)
    headers = {"Authorization": f"Bearer {token}"}

    chat_res = await client.post("/api/chat", headers=headers, json={"title": "SSE Test"})
    assert chat_res.status_code == 201
    chat_id = chat_res.json()["id"]

    async def fake_stream(*args, **kwargs):
        yield "Line 1\n"
        yield "నమస్కారం\n"
        yield "```py\nprint('ok')\n```"

    with patch.object(AIService, "stream_chat", side_effect=fake_stream), patch.object(
        AIService, "generate_title", new=AsyncMock(return_value="SSE Demo")
    ):
        res = await client.post(
            f"/api/chat/{chat_id}/send",
            headers=headers,
            json={"content": "Explain this code", "stream": True},
        )
        assert res.status_code == 200
        body = res.text
        assert '{"delta": "Line 1\\n"}' in body
        assert "[DONE]" in body

    chat_after = await client.get(f"/api/chat/{chat_id}", headers=headers)
    assert chat_after.status_code == 200
    msgs = chat_after.json()["messages"]
    assert len(msgs) == 2
    assert msgs[1]["content"] == "Line 1\nనమస్కారం\n```py\nprint('ok')\n```"
    assert msgs[1]["is_error"] is False
    assert chat_after.json()["total_tokens"] > 0

    # Non-streaming AI error must set is_error=True
    with patch.object(
        AIService, "chat", new=AsyncMock(side_effect=AIServiceError("⚠️ Provider offline"))
    ):
        err_res = await client.post(
            f"/api/chat/{chat_id}/send",
            headers=headers,
            json={"content": "Trigger error", "stream": False},
        )
        assert err_res.status_code == 200
        assert err_res.json()["is_error"] is True


# ── PR 3 Tests: Memory Isolation, Scoring & Settings ─────────────────────────

@pytest.mark.asyncio
async def test_memory_profile_isolation_and_relevance_scoring(client: AsyncClient):
    token, _ = await _register_user(client)
    headers = {"Authorization": f"Bearer {token}"}

    prof_a = (await client.post("/api/profile", headers=headers, json={"name": "Work"})).json()["id"]
    prof_b = (await client.post("/api/profile", headers=headers, json={"name": "Personal"})).json()["id"]

    await client.post(
        "/api/memory",
        headers=headers,
        json={"title": "Client Budget", "content": "Acme budget is 5000", "profile_id": prof_a, "importance": 10},
    )
    await client.post(
        "/api/memory",
        headers=headers,
        json={"title": "Gym Schedule", "content": "Workout budget time 6am", "profile_id": prof_b, "importance": 10},
    )

    # Search scoped to prof_a must not leak prof_b
    res_a = await client.post(
        "/api/memory/search",
        headers=headers,
        json={"query": "budget", "profile_id": prof_a},
    )
    assert res_a.status_code == 200
    titles_a = [m["title"] for m in res_a.json()]
    assert "Client Budget" in titles_a
    assert "Gym Schedule" not in titles_a

    # Completely unrelated query must return [] even with importance=10
    res_none = await client.post(
        "/api/memory/search",
        headers=headers,
        json={"query": "quantum entanglement", "profile_id": prof_a},
    )
    assert res_none.status_code == 200
    assert res_none.json() == []

    # Shared memory + no-profile build_context must only return shared memories
    await client.post(
        "/api/memory",
        headers=headers,
        json={"title": "Shared Budget Rule", "content": "Shared budget policy", "importance": 5},
    )
    from app.core.database import AsyncSessionLocal
    from app.services.memory_service import MemoryService

    user_me = (await client.get("/api/auth/me", headers=headers)).json()["id"]
    async with AsyncSessionLocal() as db_sess:
        ctx = await MemoryService(db_sess).build_context(user_me, "budget", profile_id=None)
        assert ctx is not None
        assert "Shared Budget Rule" in ctx
        assert "Client Budget" not in ctx
        assert "Gym Schedule" not in ctx


@pytest.mark.asyncio
async def test_settings_masked_key_and_ai_service_wiring(client: AsyncClient):
    token, _ = await _register_user(client)
    headers = {"Authorization": f"Bearer {token}"}

    upd = await client.patch(
        "/api/settings",
        headers=headers,
        json={
            "ai_provider": "openai",
            "default_model": "llama-3.3-70b-versatile",
            "openai_api_key": "gsk_test_secret_12345",
        },
    )
    assert upd.status_code == 200
    data = upd.json()
    assert data["has_openai_api_key"] is True
    assert "openai_api_key" not in data

    fake_setting = SimpleNamespace(
        ai_provider="openai",
        default_model="llama-3.3-70b-versatile",
        openai_api_key="gsk_test_secret_12345",
        ollama_url="http://localhost:11434",
    )
    ai = AIService.from_user_context(setting=fake_setting)
    assert ai.provider == "openai"
    assert ai.model == "llama-3.3-70b-versatile"
    assert ai.api_key == "gsk_test_secret_12345"


# ── PR 4 Tests: File Validation, Extraction Failure & Automation Safety ──────

@pytest.mark.asyncio
async def test_file_magic_validation_and_authenticated_download(client: AsyncClient):
    token, _ = await _register_user(client)
    headers = {"Authorization": f"Bearer {token}"}

    # Spoofed PDF (not %PDF-) must be rejected with 415
    spoof = await client.post(
        "/api/files/upload",
        headers=headers,
        files={"file": ("malware.pdf", b"MZ\x90\x00not_a_pdf", "application/pdf")},
    )
    assert spoof.status_code == 415

    # Valid TXT upload + authenticated download
    txt_bytes = b"Spidy AI verified document content."
    up = await client.post(
        "/api/files/upload",
        headers=headers,
        files={"file": ("notes.txt", txt_bytes, "text/plain")},
    )
    assert up.status_code == 201
    doc_id = up.json()["id"]

    # Unauthenticated download rejected
    assert (await client.get(f"/api/files/{doc_id}/download")).status_code == 401
    # Authenticated download succeeds
    dl = await client.get(f"/api/files/{doc_id}/download", headers=headers)
    assert dl.status_code == 200
    assert dl.content == txt_bytes

    # Corrupt DOCX passes ZIP magic check? No, corrupt non-ZIP fails 415; corrupt ZIP fails extraction -> failed
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("corrupt.txt", "not a valid docx structure")
    corrupt_docx = await client.post(
        "/api/files/upload",
        headers=headers,
        files={
            "file": (
                "bad.docx",
                buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert corrupt_docx.status_code == 201
    bad_id = corrupt_docx.json()["id"]
    bad_doc = await client.get(f"/api/files/{bad_id}", headers=headers)
    assert bad_doc.status_code == 200
    assert bad_doc.json()["status"] == "failed"


@pytest.mark.asyncio
async def test_automation_handles_braces_and_ai_errors(client: AsyncClient):
    ai_mock = AIService(provider="openai", model="gpt-4o", api_key="test")
    with patch.object(ai_mock, "chat", new=AsyncMock(return_value="Generated OK")):
        svc = AutomationService(ai_mock)
        res = await svc.generate(
            "proposal",
            {"job_title": "API {v2}", "job_description": "Need JSON: {\"key\": \"val\"}"},
        )
        assert res.content == "Generated OK"

    token, _ = await _register_user(client)
    headers = {"Authorization": f"Bearer {token}"}
    with patch.object(
        AIService, "chat", new=AsyncMock(side_effect=AIServiceError("⚠️ Provider down"))
    ):
        gen = await client.post(
            "/api/tasks/generate",
            headers=headers,
            json={"task_type": "proposal", "params": {"job_title": "Test"}},
        )
        assert gen.status_code == 502
        tasks = (await client.get("/api/tasks", headers=headers)).json()
        assert any(t["status"] == "failed" for t in tasks)


@pytest.mark.asyncio
async def test_new_user_inherits_configured_ai_defaults(client: AsyncClient):
    from app.core.config import settings as app_settings

    with (
        patch.object(app_settings, "AI_PROVIDER", "openai"),
        patch.object(app_settings, "DEFAULT_AI_MODEL", "openai/gpt-oss-120b"),
    ):
        token, _ = await _register_user(client)
        res = await client.get(
            "/api/settings",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert res.status_code == 200
        body = res.json()
        assert body["ai_provider"] == "openai"
        assert body["default_model"] == "openai/gpt-oss-120b"


@pytest.mark.asyncio
async def test_task_docx_export_generates_valid_word_document(client: AsyncClient):
    import io
    from docx import Document as WordDocument

    token, _ = await _register_user(client)
    headers = {"Authorization": f"Bearer {token}"}

    sample_invoice = (
        "# INVOICE\n\n"
        "**Invoice #:** INV-101\n\n"
        "| # | Description | Qty | Unit Price | Line Total |\n"
        "|---|---|---|---|---|\n"
        "| 1 | AI Engineering | 1 | $1,000.00 | $1,000.00 |\n\n"
        "## Summary\n"
        "- **Total Amount Due:** $1,000.00\n"
    )
    with patch.object(AIService, "chat", new=AsyncMock(return_value=sample_invoice)):
        created = await client.post(
            "/api/tasks/generate",
            headers=headers,
            json={
                "title": "Invoice INV-101",
                "task_type": "invoice",
                "params": {"invoice_number": "INV-101"},
            },
        )
    assert created.status_code == 201
    task_id = created.json()["id"]

    # Unauthenticated export rejected
    assert (await client.get(f"/api/tasks/{task_id}/export?format=docx")).status_code == 401

    res = await client.get(f"/api/tasks/{task_id}/export?format=docx", headers=headers)
    assert res.status_code == 200
    assert res.content.startswith(b"PK")
    assert "wordprocessingml.document" in res.headers["content-type"]

    doc = WordDocument(io.BytesIO(res.content))
    assert any("INVOICE" in p.text for p in doc.paragraphs)
    assert len(doc.tables) == 1
    assert doc.tables[0].cell(1, 1).text == "AI Engineering"


