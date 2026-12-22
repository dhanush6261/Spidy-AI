"""
Spidy AI — Authentication Router
Handles register, login, token refresh, logout, profile management.
"""
from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Annotated, Literal

from fastapi import APIRouter, Body, Depends, HTTPException, Request, UploadFile, File, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_password_reset_token,
    create_refresh_token,
    decode_token_claims,
    hash_password,
    verify_password,
)
from app.models.revoked_token import RevokedToken, UserTokenVersion
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.auth import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LogoutRequest,
    PasswordChange,
    RefreshRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserLogin,
    UserOut,
    UserRegister,
    UserUpdate,
)

logger = logging.getLogger(__name__)
router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login/form")


async def _get_token_version(db: AsyncSession, user_id: str) -> int:
    stmt = select(UserTokenVersion.version).where(
        UserTokenVersion.user_id == user_id,
        UserTokenVersion.is_deleted == False,  # noqa: E712
    )
    res = await db.execute(stmt)
    ver = res.scalar_one_or_none()
    return ver if ver is not None else 1


async def _bump_token_version(db: AsyncSession, user_id: str) -> int:
    stmt = select(UserTokenVersion).where(
        UserTokenVersion.user_id == user_id,
        UserTokenVersion.is_deleted == False,  # noqa: E712
    )
    res = await db.execute(stmt)
    row = res.scalar_one_or_none()
    if row:
        row.version += 1
        await db.flush()
        return row.version
    row = UserTokenVersion(user_id=user_id, version=2)
    db.add(row)
    await db.flush()
    return row.version


async def _revoke_token_claims(
    db: AsyncSession, payload: dict, expected_type: Literal["access", "refresh", "password_reset"]
) -> None:
    jti = payload.get("jti")
    sub = payload.get("sub")
    if not jti or not sub:
        return
    existing = await db.execute(select(RevokedToken.id).where(RevokedToken.jti == jti))
    if existing.scalar_one_or_none() is not None:
        return
    exp_ts = payload.get("exp")
    expires_at = datetime.fromtimestamp(exp_ts, tz=timezone.utc) if isinstance(exp_ts, (int, float)) else None
    db.add(RevokedToken(jti=str(jti), user_id=str(sub), token_type=expected_type, expires_at=expires_at))
    await db.flush()


async def _validate_active_token(
    db: AsyncSession,
    token: str,
    expected_type: Literal["access", "refresh", "password_reset"],
) -> dict:
    payload = decode_token_claims(token, expected_type)
    jti = payload.get("jti")
    if jti:
        revoked = await db.execute(
            select(RevokedToken.id).where(
                RevokedToken.jti == str(jti),
                RevokedToken.is_deleted == False,  # noqa: E712
            )
        )
        if revoked.scalar_one_or_none() is not None:
            raise JWTError("Token has been revoked")

    current_version = await _get_token_version(db, str(payload["sub"]))
    token_version = payload.get("tv", 1)
    if token_version != current_version:
        raise JWTError("Token version invalidated")
    return payload


async def _issue_token_pair(db: AsyncSession, user: User) -> TokenResponse:
    tv = await _get_token_version(db, user.id)
    access_token = create_access_token(user.id, extra_claims={"tv": tv})
    refresh_token = create_refresh_token(user.id, extra_claims={"tv": tv})
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=UserOut.model_validate(user),
    )


# ── Auth Dependency ──────────────────────────────────────────────────────────
async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: AsyncSession = Depends(get_db),
) -> User:
    """FastAPI dependency — validates JWT access token and returns the authenticated user."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = await _validate_active_token(db, token, "access")
        user_id = str(payload["sub"])
    except JWTError:
        raise credentials_exception

    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user or not user.is_active:
        raise credentials_exception
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


# ── Register ─────────────────────────────────────────────────────────────────
@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: UserRegister, db: AsyncSession = Depends(get_db)):
    """Register a new user account and return JWT tokens."""
    repo = UserRepository(db)

    if await repo.email_exists(payload.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    user = await repo.create_user(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
    )

    logger.info("New user registered: %s", user.email)
    from app.routers.logs import write_log
    await write_log(db, user_id=user.id, category="auth", action="user_registered", detail=user.email, status_code=201)

    return await _issue_token_pair(db, user)


# ── Login (JSON) ──────────────────────────────────────────────────────────────
@router.post("/login", response_model=TokenResponse)
async def login(payload: UserLogin, db: AsyncSession = Depends(get_db)):
    """Authenticate a user and return JWT access + refresh tokens."""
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
            detail="Account is disabled. Please contact support.",
        )

    logger.info("User logged in: %s", user.email)
    from app.routers.logs import write_log
    await write_log(db, user_id=user.id, category="auth", action="user_login", detail=user.email, status_code=200)

    return await _issue_token_pair(db, user)


# ── Login (OAuth2 Form — for Swagger UI) ────────────────────────────────────
@router.post("/login/form", response_model=TokenResponse, include_in_schema=False)
async def login_form(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: AsyncSession = Depends(get_db),
):
    """OAuth2 form-based login for Swagger UI integration."""
    repo = UserRepository(db)
    user = await repo.get_by_email(form.username)

    if not user or not verify_password(form.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return await _issue_token_pair(db, user)


# ── Refresh Token ─────────────────────────────────────────────────────────────
@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(payload: RefreshRequest, db: AsyncSession = Depends(get_db)):
    """Exchange a valid refresh token for a new token pair (with rotation)."""
    try:
        claims = await _validate_active_token(db, payload.refresh_token, "refresh")
        user_id = str(claims["sub"])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    await _revoke_token_claims(db, claims, "refresh")
    return await _issue_token_pair(db, user)


# ── Logout ────────────────────────────────────────────────────────────────────
@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    token: Annotated[str, Depends(oauth2_scheme)],
    current_user: CurrentUser,
    payload: LogoutRequest | None = Body(default=None),
    db: AsyncSession = Depends(get_db),
):
    """Revoke the current access token and optional refresh token."""
    try:
        access_claims = decode_token_claims(token, "access")
        await _revoke_token_claims(db, access_claims, "access")
    except JWTError:
        pass

    if payload and payload.refresh_token:
        try:
            refresh_claims = decode_token_claims(payload.refresh_token, "refresh")
            if str(refresh_claims.get("sub")) == current_user.id:
                await _revoke_token_claims(db, refresh_claims, "refresh")
        except JWTError:
            pass


# ── Get Current User ──────────────────────────────────────────────────────────
@router.get("/me", response_model=UserOut)
async def get_me(current_user: CurrentUser):
    """Return the authenticated user's profile."""
    return UserOut.model_validate(current_user)


# ── Update Profile ────────────────────────────────────────────────────────────
@router.patch("/me", response_model=UserOut)
async def update_me(
    payload: UserUpdate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Update the authenticated user's profile fields."""
    repo = UserRepository(db)
    updates = payload.model_dump(exclude_none=True)
    updated_user = await repo.update(current_user.id, **updates)
    if not updated_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserOut.model_validate(updated_user)


# ── Change Password ───────────────────────────────────────────────────────────
@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    payload: PasswordChange,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Change the authenticated user's password."""
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    repo = UserRepository(db)
    await repo.update(current_user.id, password_hash=hash_password(payload.new_password))
    await _bump_token_version(db, current_user.id)


# ── Forgot / Reset Password ──────────────────────────────────────────────────
def _send_reset_email(to_email: str, reset_url: str) -> None:
    import smtplib
    from email.message import EmailMessage
    from app.core.config import settings

    msg = EmailMessage()
    msg["Subject"] = f"{settings.APP_NAME} — Password Reset"
    msg["From"] = settings.FROM_EMAIL
    msg["To"] = to_email
    msg.set_content(
        f"Hello,\n\nReset your {settings.APP_NAME} password using the link below (valid for 15 minutes):\n\n"
        f"{reset_url}\n\nIf you did not request this, you can safely ignore this email."
    )
    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
        server.starttls()
        if settings.SMTP_USER and settings.SMTP_PASSWORD:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.send_message(msg)


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
async def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Initiate password reset by sending a time-limited reset token via email (when SMTP is configured)."""
    import asyncio
    from app.core.config import settings

    repo = UserRepository(db)
    user = await repo.get_by_email(payload.email)
    dev_token: str | None = None

    if user and user.is_active:
        tv = await _get_token_version(db, user.id)
        token = create_password_reset_token(user.id, extra_claims={"tv": tv})
        origin = request.headers.get("origin") or (settings.CORS_ORIGINS[0] if settings.CORS_ORIGINS else "http://localhost:5173")
        reset_url = f"{origin.rstrip('/')}/reset-password?token={token}"

        if settings.SMTP_HOST:
            try:
                await asyncio.to_thread(_send_reset_email, user.email, reset_url)
            except Exception as exc:
                logger.warning("Failed to send password reset email: %s", exc)
        elif settings.ENVIRONMENT != "production":
            dev_token = token
        else:
            logger.warning("Password reset requested for %s but SMTP_HOST is not configured", user.email)

    return ForgotPasswordResponse(
        message="If an account with that email exists, password reset instructions have been sent.",
        dev_reset_token=dev_token,
    )


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
async def reset_password(
    payload: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    """Complete password reset using a valid single-use reset token."""
    try:
        claims = await _validate_active_token(db, payload.token, "password_reset")
        user_id = str(claims["sub"])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token",
        )

    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid reset request")

    await repo.update(user.id, password_hash=hash_password(payload.new_password))
    await _revoke_token_claims(db, claims, "password_reset")
    await _bump_token_version(db, user.id)
    from app.routers.logs import write_log
    await write_log(db, user_id=user.id, category="auth", action="password_reset", detail=user.email, status_code=204)


# ── Avatar Upload ─────────────────────────────────────────────────────────────
@router.post("/avatar", response_model=UserOut)
async def upload_avatar(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    file: UploadFile = File(...),
):
    """Upload a new avatar image for the authenticated user."""
    from app.core.config import settings

    allowed_types = {
        "image/jpeg": "jpg",
        "image/png": "png",
        "image/webp": "webp",
        "image/gif": "gif",
    }
    ext = allowed_types.get(file.content_type or "")
    if not ext:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only JPEG, PNG, WebP and GIF images are allowed",
        )

    max_avatar_bytes = 5 * 1024 * 1024
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(64 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > max_avatar_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="Avatar image must be 5 MB or smaller",
            )
        chunks.append(chunk)
    data = b"".join(chunks)

    # Verify image magic bytes
    valid_sig = (
        (ext == "jpg" and data.startswith(b"\xff\xd8\xff"))
        or (ext == "png" and data.startswith(b"\x89PNG\r\n\x1a\n"))
        or (ext == "gif" and data.startswith((b"GIF87a", b"GIF89a")))
        or (ext == "webp" and data.startswith(b"RIFF") and data[8:12] == b"WEBP")
    )
    if not valid_sig:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Invalid image file signature",
        )

    avatar_dir = settings.uploads_path / "avatars"
    avatar_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{current_user.id}.{ext}"
    dest = avatar_dir / filename
    dest.write_bytes(data)

    avatar_url = f"/uploads/avatars/{filename}"
    repo = UserRepository(db)
    updated = await repo.update(current_user.id, avatar=avatar_url)
    return UserOut.model_validate(updated)
