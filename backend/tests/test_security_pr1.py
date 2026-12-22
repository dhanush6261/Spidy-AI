"""
PR 1 Security & Auth Hardening — Automated Acceptance Tests
Uses an isolated temporary SQLite database and never modifies production data.
"""
from __future__ import annotations

import os
import tempfile
import uuid
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError

# Configure isolated test environment before importing app modules
_TEST_DB = Path(tempfile.gettempdir()) / f"spidy_pr1_test_{uuid.uuid4().hex}.db"
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_TEST_DB.as_posix()}"
os.environ["SECRET_KEY"] = "test-only-secret-key-at-least-32-chars-long!"
os.environ["ENVIRONMENT"] = "development"

from app.core.config import Settings  # noqa: E402
from app.core.database import create_all_tables, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest_asyncio.fixture(scope="module", autouse=True)
async def setup_test_db():
    await create_all_tables()
    yield
    await engine.dispose()
    _TEST_DB.unlink(missing_ok=True)


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
        yield c


def test_production_rejects_default_secret():
    with pytest.raises(ValidationError):
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="change-me-in-production-use-openssl-rand-hex-32",
        )
    with pytest.raises(ValidationError):
        Settings(ENVIRONMENT="production", SECRET_KEY="too-short")

    prod_ok = Settings(
        ENVIRONMENT="production",
        SECRET_KEY="a-strong-random-production-secret-key-32-plus",
    )
    assert prod_ok.ENVIRONMENT == "production"


@pytest.mark.asyncio
async def test_token_type_enforcement_and_rotation_and_logout(client: AsyncClient):
    email = f"sec_{uuid.uuid4().hex[:8]}@example.com"
    reg = await client.post(
        "/api/auth/register",
        json={"name": "Sec User", "email": email, "password": "Password123"},
    )
    assert reg.status_code == 201
    tokens = reg.json()
    access_1 = tokens["access_token"]
    refresh_1 = tokens["refresh_token"]

    # Refresh token must NOT authenticate protected endpoints
    res_wrong_access = await client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {refresh_1}"}
    )
    assert res_wrong_access.status_code == 401

    # Access token must NOT mint refresh tokens
    res_wrong_refresh = await client.post(
        "/api/auth/refresh", json={"refresh_token": access_1}
    )
    assert res_wrong_refresh.status_code == 401

    # Valid refresh rotates token pair and revokes old refresh token
    ref_ok = await client.post("/api/auth/refresh", json={"refresh_token": refresh_1})
    assert ref_ok.status_code == 200
    access_2 = ref_ok.json()["access_token"]
    refresh_2 = ref_ok.json()["refresh_token"]

    ref_replay = await client.post("/api/auth/refresh", json={"refresh_token": refresh_1})
    assert ref_replay.status_code == 401

    # Logout revokes both access_2 and refresh_2
    out = await client.post(
        "/api/auth/logout",
        headers={"Authorization": f"Bearer {access_2}"},
        json={"refresh_token": refresh_2},
    )
    assert out.status_code == 204

    me_after_logout = await client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {access_2}"}
    )
    assert me_after_logout.status_code == 401

    ref_after_logout = await client.post(
        "/api/auth/refresh", json={"refresh_token": refresh_2}
    )
    assert ref_after_logout.status_code == 401


@pytest.mark.asyncio
async def test_change_password_invalidates_existing_sessions(client: AsyncClient):
    email = f"pwd_{uuid.uuid4().hex[:8]}@example.com"
    reg = await client.post(
        "/api/auth/register",
        json={"name": "Pwd User", "email": email, "password": "Password123"},
    )
    assert reg.status_code == 201
    access_old = reg.json()["access_token"]
    refresh_old = reg.json()["refresh_token"]

    chg = await client.post(
        "/api/auth/change-password",
        headers={"Authorization": f"Bearer {access_old}"},
        json={"current_password": "Password123", "new_password": "NewPassword123"},
    )
    assert chg.status_code == 204

    # Old tokens must now fail
    assert (
        await client.get("/api/auth/me", headers={"Authorization": f"Bearer {access_old}"})
    ).status_code == 401
    assert (
        await client.post("/api/auth/refresh", json={"refresh_token": refresh_old})
    ).status_code == 401

    # New login works
    login = await client.post(
        "/api/auth/login",
        json={"email": email, "password": "NewPassword123"},
    )
    assert login.status_code == 200
    access_new = login.json()["access_token"]
    assert (
        await client.get("/api/auth/me", headers={"Authorization": f"Bearer {access_new}"})
    ).status_code == 200


@pytest.mark.asyncio
async def test_profile_ownership_enforced_on_chat_and_memory(client: AsyncClient):
    user_a = await client.post(
        "/api/auth/register",
        json={"name": "User A", "email": f"ua_{uuid.uuid4().hex[:8]}@example.com", "password": "Password123"},
    )
    user_b = await client.post(
        "/api/auth/register",
        json={"name": "User B", "email": f"ub_{uuid.uuid4().hex[:8]}@example.com", "password": "Password123"},
    )
    token_a = user_a.json()["access_token"]
    token_b = user_b.json()["access_token"]

    prof_a = await client.post(
        "/api/profile",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"name": "Private Profile A"},
    )
    assert prof_a.status_code == 201
    prof_a_id = prof_a.json()["id"]

    # User B must not attach User A's profile_id to a chat or memory
    chat_b = await client.post(
        "/api/chat",
        headers={"Authorization": f"Bearer {token_b}"},
        json={"title": "Cross-user test", "profile_id": prof_a_id},
    )
    assert chat_b.status_code == 404

    mem_b = await client.post(
        "/api/memory",
        headers={"Authorization": f"Bearer {token_b}"},
        json={"title": "Cross-user mem", "content": "secret", "profile_id": prof_a_id},
    )
    assert mem_b.status_code == 404
