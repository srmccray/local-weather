"""SQL adapter for the Kp forecast (TASK-0122): upsert by period start, read a span."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from almanac.tables import kp_forecast


@dataclass(frozen=True)
class Kp:
    """One 3-hour period: its UTC start, Kp in thirds, and ``observed``/``estimated``/
    ``predicted``."""

    start: datetime
    kp: float
    kind: str
    scale: str | None = None


class KpStore:
    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine

    async def record(self, periods: Sequence[Kp], fetched_at: datetime) -> int:
        """Replace the periods by start time; return how many starts are new."""
        if not periods:
            return 0
        starts = [p.start for p in periods]
        key = kp_forecast.c.start.in_(starts)
        rows = [
            {
                "start": p.start,
                "kp": p.kp,
                "kind": p.kind,
                "scale": p.scale,
                "fetched_at": fetched_at,
            }
            for p in periods
        ]
        async with self.engine.begin() as conn:
            known = len((await conn.scalars(sa.select(kp_forecast.c.start).where(key))).all())
            await conn.execute(kp_forecast.delete().where(key))
            await conn.execute(kp_forecast.insert(), rows)
        return len(rows) - known

    async def between(self, start: datetime, end: datetime) -> list[Kp]:
        """Periods starting in ``[start, end)``, oldest first."""
        query = (
            sa.select(kp_forecast)
            .where(kp_forecast.c.start >= start, kp_forecast.c.start < end)
            .order_by(kp_forecast.c.start)
        )
        async with self.engine.connect() as conn:
            rows = (await conn.execute(query)).all()
        return [Kp(r.start, r.kp, r.kind, r.scale) for r in rows]

    async def newest_fetch(self) -> datetime | None:
        async with self.engine.connect() as conn:
            return await conn.scalar(sa.select(sa.func.max(kp_forecast.c.fetched_at)))
