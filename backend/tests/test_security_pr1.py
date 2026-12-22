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


@pytest.mark.asyncio
async def test_forgot_and_reset_password_flow(client: AsyncClient):
    email = f"rst_{uuid.uuid4().hex[:8]}@example.com"
    reg = await client.post(
        "/api/auth/register",
        json={"name": "Reset User", "email": email, "password": "Password123"},
    )
    assert reg.status_code == 201
    old_access = reg.json()["access_token"]

    # Non-existent email returns same generic message without token
    fp_missing = await client.post(
        "/api/auth/forgot-password", json={"email": "nobody@example.com"}
    )
    assert fp_missing.status_code == 200
    assert fp_missing.json()["dev_reset_token"] is None

    # Valid email in development returns dev_reset_token
    fp_ok = await client.post("/api/auth/forgot-password", json={"email": email})
    assert fp_ok.status_code == 200
    reset_token = fp_ok.json()["dev_reset_token"]
    assert reset_token

    # Reset token must NOT work as Bearer access token
    assert (
        await client.get("/api/auth/me", headers={"Authorization": f"Bearer {reset_token}"})
    ).status_code == 401

    # Reset password succeeds
    rst = await client.post(
        "/api/auth/reset-password",
        json={"token": reset_token, "new_password": "ResetPass123"},
    )
    assert rst.status_code == 204

    # Replay same reset token must fail (single-use)
    rst_replay = await client.post(
        "/api/auth/reset-password",
        json={"token": reset_token, "new_password": "AnotherPass123"},
    )
    assert rst_replay.status_code == 400

    # Old access token is invalidated
    assert (
        await client.get("/api/auth/me", headers={"Authorization": f"Bearer {old_access}"})
    ).status_code == 401


@pytest.mark.asyncio
async def test_api_key_encrypted_at_rest_and_security_headers(client: AsyncClient):
    from sqlalchemy import select
    from app.core.database import get_db_context
    from app.models.setting import Setting
    from app.services.ai_service import AIService

    email = f"enc_{uuid.uuid4().hex[:8]}@example.com"
    reg = await client.post(
        "/api/auth/register",
        json={"name": "Enc User", "email": email, "password": "Password123"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    user_id = reg.json()["user"]["id"]

    # Security headers present
    health = await client.get("/health")
    assert health.headers.get("X-Content-Type-Options") == "nosniff"
    assert health.headers.get("X-Frame-Options") == "DENY"
    assert "strict-origin" in (health.headers.get("Referrer-Policy") or "")

    # Save API key -> must be encrypted in DB, decrypted in AIService
    raw_secret = "gsk_super_secret_test_key_12345"
    upd = await client.patch(
        "/api/settings",
        headers={"Authorization": f"Bearer {token}"},
        json={"openai_api_key": raw_secret},
    )
    assert upd.status_code == 200
    assert upd.json()["has_openai_api_key"] is True

    async with get_db_context() as db:
        row = (await db.execute(select(Setting).where(Setting.user_id == user_id))).scalar_one()
        assert row.openai_api_key is not None
        assert row.openai_api_key.startswith("enc:v1:")
        assert raw_secret not in row.openai_api_key
        ai = AIService.from_user_context(setting=row)
        assert ai.api_key == raw_secret


@pytest.mark.asyncio
async def test_otp_channels_and_bruteforce_lockout(client: AsyncClient):
    email = f"otp_{uuid.uuid4().hex[:8]}@example.com"
    reg = await client.post(
        "/api/auth/register",
        json={
            "name": "OTP User",
            "email": email,
            "password": "Password123",
            "phone_number": "+919876543210",
            "verification_channel": "sms",
        },
    )
    assert reg.status_code == 201
    assert reg.json()["user"]["phone_number"] == "+919876543210"

    # Request reset OTP via SMS
    fp_sms = await client.post(
        "/api/auth/forgot-password",
        json={"email": email, "channel": "sms"},
    )
    assert fp_sms.status_code == 200
    assert fp_sms.json()["channel"] == "sms"
    otp = fp_sms.json()["dev_otp"]
    assert otp and len(otp) == 6 and otp.isdigit()

    # 5 wrong attempts lock the OTP
    for _ in range(5):
        bad = await client.post(
            "/api/auth/reset-password",
            json={"email": email, "otp": "000000", "new_password": "NewPassword123"},
        )
        assert bad.status_code == 400

    # Even the real OTP is rejected after lockout
    locked = await client.post(
        "/api/auth/reset-password",
        json={"email": email, "otp": otp, "new_password": "NewPassword123"},
    )
    assert locked.status_code == 400

    # Request fresh OTP via email and reset password
    fp_email = await client.post(
        "/api/auth/forgot-password",
        json={"email": email, "channel": "email"},
    )
    assert fp_email.status_code == 200
    new_otp = fp_email.json()["dev_otp"]
    ok = await client.post(
        "/api/auth/reset-password",
        json={"email": email, "otp": new_otp, "new_password": "NewPassword123"},
    )
    assert ok.status_code == 204
    login_new = await client.post(
        "/api/auth/login",
        json={"email": email, "password": "NewPassword123"},
    )
    assert login_new.status_code == 200


@pytest.mark.asyncio
async def test_admin_portal_rbac_approvals_analytics_and_delete(client: AsyncClient):
    from unittest.mock import patch
    from app.core.config import settings as app_settings

    admin_email = f"boss_{uuid.uuid4().hex[:8]}@example.com"
    user_email = f"member_{uuid.uuid4().hex[:8]}@example.com"

    with patch.object(app_settings, "ADMIN_EMAIL", admin_email):
        reg_admin = await client.post(
            "/api/auth/register",
            json={"name": "Boss Admin", "email": admin_email, "password": "Password123"},
        )
        assert reg_admin.status_code == 201
        assert reg_admin.json()["user"]["is_admin"] is True

    reg_user = await client.post(
        "/api/auth/register",
        json={"name": "Regular User", "email": user_email, "password": "Password123"},
    )
    assert reg_user.status_code == 201
    user_token = reg_user.json()["access_token"]
    user_id = reg_user.json()["user"]["id"]

    # Non-admin must be blocked from Admin Login & Admin APIs (403)
    assert (
        await client.post("/api/admin/login", json={"email": user_email, "password": "Password123"})
    ).status_code == 403
    assert (
        await client.get("/api/admin/analytics", headers={"Authorization": f"Bearer {user_token}"})
    ).status_code == 403
    assert (
        await client.get("/api/admin/users", headers={"Authorization": f"Bearer {user_token}"})
    ).status_code == 403

    # Regular user submits an Admin Approval Request
    req = await client.post(
        "/api/admin/request-access",
        json={"email": user_email, "password": "Password123"},
    )
    assert req.status_code == 200
    assert req.json()["status"] == "pending"

    # Admin logs in via dedicated Admin Login
    adm_login = await client.post(
        "/api/admin/login",
        json={"email": admin_email, "password": "Password123"},
    )
    assert adm_login.status_code == 200
    adm_token = adm_login.json()["access_token"]
    adm_id = adm_login.json()["user"]["id"]
    adm_headers = {"Authorization": f"Bearer {adm_token}"}

    # Analytics & pending approval queue
    analytics = await client.get("/api/admin/analytics", headers=adm_headers)
    assert analytics.status_code == 200
    assert analytics.json()["kpis"]["pending_approvals"] >= 1

    pending = await client.get("/api/admin/users?filter_by=pending_admin", headers=adm_headers)
    assert pending.status_code == 200
    assert any(u["id"] == user_id for u in pending.json())

    # Approve user -> user can now log in to Admin Portal
    approve = await client.patch(
        f"/api/admin/users/{user_id}",
        headers=adm_headers,
        json={"admin_action": "approve"},
    )
    assert approve.status_code == 200
    assert approve.json()["is_admin"] is True

    promoted_login = await client.post(
        "/api/admin/login",
        json={"email": user_email, "password": "Password123"},
    )
    assert promoted_login.status_code == 200

    # Admin cannot self-delete
    assert (await client.delete(f"/api/admin/users/{adm_id}", headers=adm_headers)).status_code == 400

    # Admin deletes user -> user's existing token is immediately revoked
    del_res = await client.delete(f"/api/admin/users/{user_id}", headers=adm_headers)
    assert del_res.status_code == 204
    assert (
        await client.get("/api/auth/me", headers={"Authorization": f"Bearer {user_token}"})
    ).status_code == 401

    # Audit logs recorded admin actions
    logs = await client.get("/api/admin/logs?category=admin", headers=adm_headers)
    assert logs.status_code == 200
    assert any(l["action"] == "admin_user_deleted" for l in logs.json())


@pytest.mark.asyncio
async def test_login_bruteforce_lockout_and_cache_control(client: AsyncClient):
    from unittest.mock import patch
    from app.core.config import settings as app_settings

    admin_email = f"lock_{uuid.uuid4().hex[:8]}@example.com"
    with patch.object(app_settings, "ADMIN_EMAIL", admin_email):
        reg = await client.post(
            "/api/auth/register",
            json={"name": "Lock Admin", "email": admin_email, "password": "Password123"},
        )
        assert reg.status_code == 201

    # 5 wrong password attempts on /api/admin/login lock the account
    for _ in range(5):
        bad = await client.post(
            "/api/admin/login",
            json={"email": admin_email, "password": "WrongPassword999"},
        )
        assert bad.status_code == 401
        assert bad.headers.get("Cache-Control") == "no-store"

    # Even the correct password is blocked with 429 during lockout
    locked = await client.post(
        "/api/admin/login",
        json={"email": admin_email, "password": "Password123"},
    )
    assert locked.status_code == 429
