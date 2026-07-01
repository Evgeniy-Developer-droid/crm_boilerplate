import asyncio
from collections.abc import AsyncIterator, Callable, Coroutine
from contextlib import asynccontextmanager
from typing import Any, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

T = TypeVar("T")


@asynccontextmanager
async def task_session() -> AsyncIterator[AsyncSession]:
    """Each Celery task body runs inside its own `asyncio.run()` call (see `run_async`
    below), i.e. its own event loop. asyncpg connections are bound to the loop that
    created them, so the long-lived engine/pool from app.core.db can't be reused here —
    it would raise "Future attached to a different loop" on the second task. Instead we
    create a short-lived engine per task and dispose it before returning."""
    settings = get_settings()
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with session_factory() as session:
            yield session
    finally:
        await engine.dispose()


def run_async(factory: Callable[[], Coroutine[Any, Any, T]]) -> T:
    return asyncio.run(factory())
