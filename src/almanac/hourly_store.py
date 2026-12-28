"""SQL adapter for hourly history (TASK-0082): idempotent writes of hourly temperatures."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from almanac.tables import hourly_history

BATCH = 500


def _aware(t: datetime) -> datetime:
    return t if t.tzinfo else t.replace(tzinfo=UTC)


class HourlyStore:
    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine

    async def record(self, source: str, rows: Sequence[tuple[datetime, float]]) -> int:
        """Replace ``source``'s rows for these hours; returns the rows written."""
        if not rows:
            return 0
        hours = [t for t, _ in rows]
        async with self.engine.begin() as conn:
            await conn.execute(
                hourly_history.delete().where(
                    hourly_history.c.source == source,
                    hourly_history.c.hour >= min(hours),
                    hourly_history.c.hour <= max(hours),
                )
            )
            values = [{"source": source, "hour": t, "temperature_c": v} for t, v in rows]
            for i in range(0, len(values), BATCH):
                await conn.execute(hourly_history.insert(), values[i : i + BATCH])
        return len(rows)

    async def since(self, source: str, start: datetime) -> list[tuple[datetime, float]]:
        query = (
            sa.select(hourly_history.c.hour, hourly_history.c.temperature_c)
            .where(hourly_history.c.source == source, hourly_history.c.hour >= start)
            .order_by(hourly_history.c.hour)
        )
        async with self.engine.connect() as conn:
            return [(_aware(t), v) for t, v in await conn.execute(query)]

    async def through(self, source: str) -> datetime | None:
        query = sa.select(sa.func.max(hourly_history.c.hour)).where(
            hourly_history.c.source == source
        )
        async with self.engine.connect() as conn:
            last = (await conn.execute(query)).scalar()
        return None if last is None else _aware(last)
