"""
Spidy AI — Authentication Router
Handles register, login, token refresh, logout, profile management.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import logging
from typing import Annotated, Literal
from uuid import uuid4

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
    generate_otp_code,
    hash_otp,
    hash_password,
    verify_otp_hash,
    verify_password,
)
from app.models.otp_code import OtpCode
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
    VerifyOtpRequest,
)
from app.services.notification_service import send_email_otp, send_sms_otp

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


async def _issue_token_pair(
    db: AsyncSession,
    user: User,
    *,
    access_expires_delta: timedelta | None = None,
    extra_claims: dict | None = None,
) -> TokenResponse:
    tv = await _get_token_version(db, user.id)
    claims = {"tv": tv, **(extra_claims or {})}
    access_token = create_access_token(
        user.id,
        extra_claims=claims,
        expires_delta=access_expires_delta,
    )
    refresh_token = create_refresh_token(user.id, extra_claims={"tv": tv})
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=UserOut.model_validate(user),
    )


async def _verify_login_with_lockout(
    db: AsyncSession,
    email: str,
    password: str,
) -> User:
    """Authenticate user credentials with persistent 5-attempt / 15-minute brute-force lockout."""
    repo = UserRepository(db)
    user = await repo.get_by_email(email)
    now = datetime.now(timezone.utc)

    if user and user.locked_until:
        locked_until = user.locked_until
        if locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        if locked_until > now:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Account temporarily locked due to too many failed attempts. Try again in 15 minutes.",
            )
        user.locked_until = None
        user.failed_login_attempts = 0

    if not user or not verify_password(password, user.password_hash):
        if user:
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= 5:
                user.locked_until = now + timedelta(minutes=15)
                from app.routers.logs import write_log

                await write_log(
                    db,
                    user_id=user.id,
                    level="warning",
                    category="auth",
                    action="account_locked",
                    detail=user.email,
                    status_code=429,
                )
            await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if user.failed_login_attempts or user.locked_until:
        user.failed_login_attempts = 0
        user.locked_until = None
        await db.flush()

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled. Please contact support.",
        )
    return user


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


async def get_current_admin(current_user: CurrentUser) -> User:
    """Require an authenticated active user with admin privileges."""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return current_user


CurrentAdmin = Annotated[User, Depends(get_current_admin)]


async def _apply_configured_admin_role(db: AsyncSession, user: User) -> None:
    """Grant admin role when user's email matches ADMIN_EMAIL env configuration."""
    from app.core.config import settings

    configured = (settings.ADMIN_EMAIL or "").strip().lower()
    if configured and user.email.lower() == configured and not user.is_admin:
        user.is_admin = True
        user.admin_request_status = "approved"
        await db.flush()


# ── Register ─────────────────────────────────────────────────────────────────
@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: UserRegister,
    db: AsyncSession = Depends(get_db),
):
    """Register a new user account, dispatch 6-digit verification OTP, and return JWT tokens."""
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
        phone_number=payload.phone_number,
    )

    channel = "sms" if (payload.verification_channel == "sms" and user.phone_number) else "email"
    await _create_and_send_otp(db, user, channel=channel, purpose="register")
    await _apply_configured_admin_role(db, user)

    logger.info("New user registered: %s", user.email)
    from app.routers.logs import write_log
    await write_log(db, user_id=user.id, category="auth", action="user_registered", detail=user.email, status_code=201)

    return await _issue_token_pair(db, user)


@router.post("/verify-otp", status_code=status.HTTP_204_NO_CONTENT)
async def verify_registration_otp(
    payload: VerifyOtpRequest,
    db: AsyncSession = Depends(get_db),
):
    """Verify a user's 6-digit registration OTP."""
    repo = UserRepository(db)
    user = await repo.get_by_email(payload.email)
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid verification code")

    await _consume_otp(db, user.id, payload.otp, purpose="register")
    await repo.update(user.id, is_verified=True)


# ── Login (JSON) ──────────────────────────────────────────────────────────────
@router.post("/login", response_model=TokenResponse)
async def login(
    payload: UserLogin,
    db: AsyncSession = Depends(get_db),
):
    """Authenticate a user and return JWT access + refresh tokens."""
    user = await _verify_login_with_lockout(db, payload.email, payload.password)

    await _apply_configured_admin_role(db, user)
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


# ── OTP & Forgot / Reset Password ────────────────────────────────────────────
async def _create_and_send_otp(
    db: AsyncSession,
    user: User,
    *,
    channel: str,
    purpose: str,
) -> str | None:
    """Create a hashed 6-digit OTP in DB, dispatch via Email or SMS, and return dev_otp outside prod."""
    from app.core.config import settings

    otp = generate_otp_code()
    salt = str(uuid4())
    record = OtpCode(
        user_id=user.id,
        channel=channel,
        purpose=purpose,
        salt=salt,
        code_hash=hash_otp(otp, salt),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
        attempts=0,
        used=False,
    )
    db.add(record)
    await db.flush()

    delivered = False
    if channel == "sms" and user.phone_number:
        delivered = await send_sms_otp(user.phone_number, otp, purpose)
    elif channel == "email":
        try:
            delivered = await send_email_otp(user.email, otp, purpose)
        except Exception as exc:
            logger.warning("Failed to send email OTP: %s", exc)

    if not delivered and settings.ENVIRONMENT != "production":
        return otp
    return None


async def _consume_otp(
    db: AsyncSession,
    user_id: str,
    otp: str,
    *,
    purpose: str,
) -> None:
    """Verify and consume the latest active 6-digit OTP, locking after 5 failed attempts."""
    stmt = (
        select(OtpCode)
        .where(
            OtpCode.user_id == user_id,
            OtpCode.purpose == purpose,
            OtpCode.used == False,  # noqa: E712
        )
        .order_by(OtpCode.created_at.desc())
        .limit(1)
    )
    record = (await db.execute(stmt)).scalar_one_or_none()
    now = datetime.now(timezone.utc)
    if not record:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired OTP")

    exp = record.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < now or record.attempts >= 5:
        record.used = True
        await db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OTP expired or locked")

    if not verify_otp_hash(otp, record.salt, record.code_hash):
        record.attempts += 1
        if record.attempts >= 5:
            record.used = True
        await db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OTP code")

    record.used = True
    await db.flush()


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
async def forgot_password(
    payload: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    """Initiate password reset by sending a 6-digit OTP via Email or Mobile SMS."""
    from app.core.config import settings

    repo = UserRepository(db)
    user = await repo.get_by_email(payload.email)
    dev_otp: str | None = None
    dev_token: str | None = None

    if user and user.is_active:
        if payload.channel == "sms" and not user.phone_number:
            return ForgotPasswordResponse(
                message="If an eligible mobile number is linked to that account, an OTP has been sent.",
                channel="sms",
            )

        dev_otp = await _create_and_send_otp(
            db, user, channel=payload.channel, purpose="reset_password"
        )
        if settings.ENVIRONMENT != "production":
            tv = await _get_token_version(db, user.id)
            dev_token = create_password_reset_token(user.id, extra_claims={"tv": tv})

    target_label = "mobile number" if payload.channel == "sms" else "email"
    return ForgotPasswordResponse(
        message=f"If an account exists, a 6-digit verification code has been sent to your {target_label}.",
        channel=payload.channel,
        dev_otp=dev_otp,
        dev_reset_token=dev_token,
    )


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
async def reset_password(
    payload: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    """Complete password reset using a 6-digit OTP (email/SMS) or single-use reset token."""
    repo = UserRepository(db)
    if payload.token:
        try:
            claims = await _validate_active_token(db, payload.token, "password_reset")
            user_id = str(claims["sub"])
        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired password reset token",
            )
        user = await repo.get_by_id(user_id)
        if not user or not user.is_active:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid reset request")
        await _revoke_token_claims(db, claims, "password_reset")
    else:
        assert payload.email and payload.otp
        user = await repo.get_by_email(payload.email)
        if not user or not user.is_active:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired OTP")
        await _consume_otp(db, user.id, payload.otp, purpose="reset_password")

    await repo.update(user.id, password_hash=hash_password(payload.new_password))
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
