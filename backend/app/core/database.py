"""
Spidy AI Personal Assistant — Async Database Engine
Provides SQLAlchemy async session factory and database lifecycle management.
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings


# ── Declarative Base ────────────────────────────────────────────────────────
class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""
    pass


def normalize_database_url(url: str) -> str:
    """Ensure Render/Heroku postgres:// or postgresql:// URLs use asyncpg."""
    if url.startswith("postgres://"):
        return "postgresql+asyncpg://" + url[len("postgres://"):]
    if url.startswith("postgresql://") and "+asyncpg" not in url.split("://", 1)[0]:
        return "postgresql+asyncpg://" + url[len("postgresql://"):]
    return url


# ── Engine ──────────────────────────────────────────────────────────────────
def _create_engine() -> AsyncEngine:
    db_url = normalize_database_url(settings.DATABASE_URL)
    connect_args: dict = {}
    # SQLite requires check_same_thread=False for async usage
    if "sqlite" in db_url:
        connect_args["check_same_thread"] = False

    return create_async_engine(
        db_url,
        echo=settings.DEBUG,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


engine: AsyncEngine = _create_engine()

# ── Session Factory ─────────────────────────────────────────────────────────
AsyncSessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


# ── Dependency ──────────────────────────────────────────────────────────────
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency — yields a database session per request."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ── Context Manager ─────────────────────────────────────────────────────────
@asynccontextmanager
async def get_db_context() -> AsyncGenerator[AsyncSession, None]:
    """Use this for background tasks that run outside a request context."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ── Table Creation ───────────────────────────────────────────────────────────
async def create_all_tables() -> None:
    """Create all tables and ensure additive columns exist on upgrades."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Idempotent upgrade for existing SQLite / PostgreSQL deployments
        dialect = conn.dialect.name
        if dialect == "postgresql":
            await conn.execute(
                text("ALTER TABLE users ADD COLUMN IF NOT EXISTS phone_number VARCHAR(30)")
            )
            await conn.execute(
                text("ALTER TABLE users ADD COLUMN IF NOT EXISTS admin_request_status VARCHAR(20) NOT NULL DEFAULT 'none'")
            )
            await conn.execute(
                text("ALTER TABLE users ADD COLUMN IF NOT EXISTS failed_login_attempts INTEGER NOT NULL DEFAULT 0")
            )
            await conn.execute(
                text("ALTER TABLE users ADD COLUMN IF NOT EXISTS locked_until TIMESTAMPTZ")
            )
        elif dialect == "sqlite":
            cols = (await conn.execute(text("PRAGMA table_info(users)"))).fetchall()
            col_names = {row[1] for row in cols}
            if "phone_number" not in col_names:
                await conn.execute(
                    text("ALTER TABLE users ADD COLUMN phone_number VARCHAR(30)")
                )
            if "admin_request_status" not in col_names:
                await conn.execute(
                    text("ALTER TABLE users ADD COLUMN admin_request_status VARCHAR(20) NOT NULL DEFAULT 'none'")
                )
            if "failed_login_attempts" not in col_names:
                await conn.execute(
                    text("ALTER TABLE users ADD COLUMN failed_login_attempts INTEGER NOT NULL DEFAULT 0")
                )
            if "locked_until" not in col_names:
                await conn.execute(
                    text("ALTER TABLE users ADD COLUMN locked_until DATETIME")
                )
