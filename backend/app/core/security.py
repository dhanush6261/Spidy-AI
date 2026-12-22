"""
Spidy AI Personal Assistant — Security Utilities
JWT creation/verification, password hashing, and token introspection.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Literal
from uuid import UUID, uuid4

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

# ── Password Context ─────────────────────────────────────────────────────────
_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain: str) -> str:
    """Return a bcrypt hash of the plain-text password."""
    return _pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """Verify a plain password against its bcrypt hash."""
    return _pwd_context.verify(plain, hashed)


# ── Token Helpers ────────────────────────────────────────────────────────────
def _utcnow() -> datetime:
    return datetime.now(tz=timezone.utc)


def create_access_token(
    subject: str | UUID,
    extra_claims: dict[str, Any] | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    """
    Create a signed JWT access token.

    Args:
        subject: Usually the user UUID (stored as ``sub`` claim).
        extra_claims: Optional dictionary of additional JWT claims.
        expires_delta: Override the default expiry duration.

    Returns:
        Encoded JWT string.
    """
    expires = _utcnow() + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload: dict[str, Any] = {
        "sub": str(subject),
        "jti": str(uuid4()),
        "iat": _utcnow(),
        "exp": expires,
        "type": "access",
    }
    if extra_claims:
        payload.update(extra_claims)

    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(
    subject: str | UUID,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    """
    Create a long-lived refresh token.

    Returns:
        Encoded JWT string valid for REFRESH_TOKEN_EXPIRE_DAYS days.
    """
    expires = _utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    payload: dict[str, Any] = {
        "sub": str(subject),
        "jti": str(uuid4()),
        "iat": _utcnow(),
        "exp": expires,
        "type": "refresh",
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_password_reset_token(
    subject: str | UUID,
    extra_claims: dict[str, Any] | None = None,
    expires_minutes: int = 15,
) -> str:
    """Create a short-lived single-purpose JWT for password resets."""
    expires = _utcnow() + timedelta(minutes=expires_minutes)
    payload: dict[str, Any] = {
        "sub": str(subject),
        "jti": str(uuid4()),
        "iat": _utcnow(),
        "exp": expires,
        "type": "password_reset",
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    """
    Decode and validate a JWT token.

    Raises:
        JWTError: If the token is expired, tampered, or otherwise invalid.
    """
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])


def decode_token_claims(
    token: str,
    expected_type: Literal["access", "refresh", "password_reset"],
) -> dict[str, Any]:
    """
    Decode a JWT and enforce its expected token type and subject claim.

    Raises:
        JWTError: On signature, expiry, type mismatch, or missing subject.
    """
    payload = decode_token(token)
    if payload.get("type") != expected_type:
        raise JWTError(f"Invalid token type: expected {expected_type}")
    if not payload.get("sub"):
        raise JWTError("Token missing subject claim")
    return payload


def get_subject_from_token(
    token: str,
    expected_type: Literal["access", "refresh"] = "access",
) -> str:
    """
    Extract the ``sub`` (user ID) claim from a valid JWT of ``expected_type``.

    Raises:
        JWTError: On any validation failure or token type mismatch.
    """
    payload = decode_token_claims(token, expected_type)
    return str(payload["sub"])
