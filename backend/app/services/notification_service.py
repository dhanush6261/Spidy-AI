"""
Spidy AI — Notification Service
Dispatches 6-digit OTP verification codes via Email (SMTP) or Mobile SMS (Twilio).
"""
from __future__ import annotations

import asyncio
import logging
import smtplib
from email.message import EmailMessage

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


def _send_email_sync(to_email: str, subject: str, body: str) -> None:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.FROM_EMAIL
    msg["To"] = to_email
    msg.set_content(body)
    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
        server.starttls()
        if settings.SMTP_USER and settings.SMTP_PASSWORD:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.send_message(msg)


async def send_email_otp(to_email: str, otp: str, purpose: str) -> bool:
    """Send a 6-digit OTP via SMTP if configured; returns True when delivered."""
    if not settings.SMTP_HOST:
        logger.warning("SMTP_HOST not configured; skipping email OTP dispatch for %s", purpose)
        return False
    action = "account verification" if purpose == "register" else "password reset"
    body = (
        f"Your Spidy AI {action} code is: {otp}\n\n"
        "This code expires in 10 minutes. If you did not request this, ignore this email."
    )
    await asyncio.to_thread(_send_email_sync, to_email, f"Spidy AI {action.title()} Code", body)
    return True


async def send_sms_otp(phone_number: str, otp: str, purpose: str) -> bool:
    """Send a 6-digit OTP via Twilio REST API if configured; returns True when delivered."""
    if not (
        settings.TWILIO_ACCOUNT_SID
        and settings.TWILIO_AUTH_TOKEN
        and settings.TWILIO_FROM_NUMBER
    ):
        logger.warning("Twilio SMS not configured; skipping SMS OTP dispatch for %s", purpose)
        return False

    action = "verification" if purpose == "register" else "password reset"
    url = (
        f"https://api.twilio.com/2010-04-01/Accounts/"
        f"{settings.TWILIO_ACCOUNT_SID}/Messages.json"
    )
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            url,
            auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN),
            data={
                "To": phone_number,
                "From": settings.TWILIO_FROM_NUMBER,
                "Body": f"Spidy AI {action} OTP: {otp} (valid for 10 minutes).",
            },
        )
        if resp.status_code >= 400:
            logger.error("Twilio SMS dispatch failed (%s)", resp.status_code)
            return False
    return True
