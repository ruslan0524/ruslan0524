from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.models import Base

def make_engine(url: str):
    """Supabase/Neon manzillarini asyncpg uchun moslaydi.

    - `postgres://` / `postgresql://` -> `postgresql+asyncpg://`
    - `?sslmode=require` asyncpg'da yo'q -> connect_args ssl
    - Supabase pooler (pgbouncer) prepared statement'larni qo'llamaydi -> cache o'chiriladi
    """
    kwargs: dict = {}
    if url.startswith(("postgres://", "postgresql://")):
        url = "postgresql+asyncpg://" + url.split("://", 1)[1]
    if url.startswith("postgresql+asyncpg://"):
        base, _, query = url.partition("?")
        params = [q for q in query.split("&") if q]
        ssl = any(q.startswith("sslmode=") and q != "sslmode=disable" for q in params)
        params = [q for q in params if not q.startswith("sslmode=")]
        url = base + ("?" + "&".join(params) if params else "")
        connect_args: dict = {"statement_cache_size": 0}
        if ssl or "supabase" in base or "neon.tech" in base:
            connect_args["ssl"] = True
        kwargs["connect_args"] = connect_args
        kwargs["pool_pre_ping"] = True
    return create_async_engine(url, future=True, **kwargs)


engine = make_engine(settings.database_url)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def init_db() -> None:
    """Dev uchun jadvallarni yaratadi. Prod'da db/schema.sql / migratsiya ishlatiladi."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session
