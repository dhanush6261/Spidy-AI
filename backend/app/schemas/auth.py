"""
Spidy AI — Auth Schemas
Pydantic v2 models for authentication request/response payloads.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


class UserRegister(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    phone_number: str | None = Field(None, min_length=7, max_length=20)
    verification_channel: Literal["email", "sms"] = "email"

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str
    remember_me: bool = False


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str | None = None


class UserOut(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    name: str
    email: str
    phone_number: str | None = None
    avatar: str | None = None
    bio: str | None = None
    is_active: bool
    is_verified: bool
    is_admin: bool
    admin_request_status: str = "none"
    language: str
    created_at: datetime
    updated_at: datetime


class UserUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=255)
    bio: str | None = Field(None, max_length=1000)
    language: str | None = Field(None, max_length=10)
    avatar: str | None = None


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class VerifyOtpRequest(BaseModel):
    email: EmailStr
    otp: str = Field(..., min_length=6, max_length=6, pattern=r"^\d{6}$")


class ForgotPasswordRequest(BaseModel):
    email: EmailStr
    channel: Literal["email", "sms"] = "email"


class ForgotPasswordResponse(BaseModel):
    message: str
    channel: Literal["email", "sms"] = "email"
    dev_otp: str | None = None
    dev_reset_token: str | None = None


class ResetPasswordRequest(BaseModel):
    email: EmailStr | None = None
    otp: str | None = Field(None, min_length=6, max_length=6, pattern=r"^\d{6}$")
    token: str | None = Field(None, min_length=10)
    new_password: str = Field(..., min_length=8, max_length=128)

    @model_validator(mode="after")
    def require_otp_or_token(self) -> "ResetPasswordRequest":
        if not self.token and not (self.email and self.otp):
            raise ValueError("Provide either (email + 6-digit otp) or reset token")
        return self

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v
