"""Alembic environment: async engines for aiosqlite (local/tests) and asyncpg (Neon)."""

from __future__ import annotations

import asyncio
import os

from alembic import context
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from core.database_url import to_async_url
from observations.tables import metadata

# scripts/migrate.py sets sqlalchemy.url; the CI deploy runs `alembic upgrade head` with
# DATABASE_URL from SSM, so fall back to the environment.
url = to_async_url(
    context.config.get_main_option("sqlalchemy.url") or os.environ.get("DATABASE_URL", "")
)


def run(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


async def run_online() -> None:
    engine = create_async_engine(url, poolclass=NullPool)
    async with engine.connect() as connection:
        await connection.run_sync(run)
    await engine.dispose()


if context.is_offline_mode():
    context.configure(url=url, target_metadata=metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    asyncio.run(run_online())
