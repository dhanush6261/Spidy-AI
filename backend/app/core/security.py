"""
Spidy AI Personal Assistant — Security Utilities
JWT creation/verification, password hashing, and token introspection.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Literal
from uuid import UUID, uuid4

from cryptography.fernet import Fernet, InvalidToken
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


# ── Encryption at Rest & OTP Hashing ─────────────────────────────────────────
_ENC_PREFIX = "enc:v1:"


def _get_fernet() -> Fernet:
    raw = (settings.ENCRYPTION_KEY or settings.SECRET_KEY).encode("utf-8")
    digest = hashlib.sha256(raw).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_secret(plain: str) -> str:
    """Encrypt a sensitive string (e.g. user API key) for DB storage."""
    if not plain or plain.startswith(_ENC_PREFIX):
        return plain
    token = _get_fernet().encrypt(plain.encode("utf-8")).decode("ascii")
    return f"{_ENC_PREFIX}{token}"


def decrypt_secret(value: str | None) -> str | None:
    """Decrypt a stored secret, preserving backward compatibility for legacy values."""
    if not value:
        return None
    if not value.startswith(_ENC_PREFIX):
        return value
    try:
        raw_token = value[len(_ENC_PREFIX):].encode("ascii")
        return _get_fernet().decrypt(raw_token).decode("utf-8")
    except (InvalidToken, ValueError):
        return None


def generate_otp_code() -> str:
    """Generate a cryptographically random 6-digit numeric OTP."""
    return f"{secrets.randbelow(900000) + 100000}"


def hash_otp(code: str, salt: str) -> str:
    """Compute a salted SHA-256 digest of a 6-digit OTP."""
    return hashlib.sha256(f"{salt}:{code.strip()}".encode("utf-8")).hexdigest()


def verify_otp_hash(code: str, salt: str, expected_hash: str) -> bool:
    """Constant-time verification of a 6-digit OTP against its stored hash."""
    actual = hash_otp(code, salt)
    return hmac.compare_digest(actual, expected_hash)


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
