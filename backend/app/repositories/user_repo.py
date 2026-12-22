"""
Spidy AI — User Repository
Extends the base repository with user-specific queries.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def get_by_email(self, email: str) -> User | None:
        """Fetch an active user by their unique email address."""
        stmt = select(User).where(
            User.email == email.lower().strip(),
            User.is_deleted == False,  # noqa: E712
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def email_exists(self, email: str) -> bool:
        """Return True if the email is already registered."""
        return await self.get_by_email(email) is not None

    async def create_user(
        self,
        *,
        name: str,
        email: str,
        password_hash: str,
        phone_number: str | None = None,
        language: str = "en",
    ) -> User:
        """Create a new user and initialize their settings record."""
        user = await self.create(
            name=name,
            email=email.lower().strip(),
            password_hash=password_hash,
            phone_number=phone_number.strip() if phone_number else None,
            language=language,
        )
        # Create default settings for the user from configured provider defaults
        from app.core.config import settings as app_settings
        from app.models.setting import Setting

        default_model = (
            app_settings.DEFAULT_OLLAMA_MODEL
            if app_settings.AI_PROVIDER == "ollama"
            else app_settings.DEFAULT_AI_MODEL
        )
        setting = Setting(
            user_id=user.id,
            ai_provider=app_settings.AI_PROVIDER,
            default_model=default_model,
            ollama_url=app_settings.OLLAMA_BASE_URL,
        )
        self._session.add(setting)
        await self._session.flush()
        return user
