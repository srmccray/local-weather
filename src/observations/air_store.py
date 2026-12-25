"""SQL adapter for air quality (TASK-0015): replace by (source, time, parameter)."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from observations.aqi import AirReading, AirSummary, summarize
from observations.tables import air_quality


class AirStore:
    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine

    async def record(self, source: str, readings: Sequence[AirReading]) -> int:
        """Write one source's readings; a later model run overwrites its hours. Returns new keys."""
        rows = [vars(r) | {"source": source} for r in readings]
        if not rows:
            return 0
        keys = {(r["time"], r["parameter"]) for r in rows}
        times = sorted({t for t, _ in keys})
        scope = sa.and_(air_quality.c.source == source, air_quality.c.time.in_(times))
        async with self.engine.begin() as conn:
            known = {
                (r.time, r.parameter)
                for r in await conn.execute(
                    sa.select(air_quality.c.time, air_quality.c.parameter).where(scope)
                )
            }
            await conn.execute(air_quality.delete().where(scope))
            await conn.execute(air_quality.insert(), rows)
        return len(keys - known)

    async def since(self, start: datetime) -> list[AirReading]:
        query = (
            sa.select(air_quality)
            .where(air_quality.c.time >= start)
            .order_by(air_quality.c.time, air_quality.c.source, air_quality.c.parameter)
        )
        async with self.engine.connect() as conn:
            rows = (await conn.execute(query)).all()
        return [
            AirReading(r.source, r.time, r.parameter, r.aqi, r.concentration, r.site) for r in rows
        ]

    async def newest(self, source: str) -> datetime | None:
        query = sa.select(sa.func.max(air_quality.c.time)).where(air_quality.c.source == source)
        async with self.engine.connect() as conn:
            newest: datetime | None = await conn.scalar(query)
        return newest

    async def summary(self, now: datetime) -> AirSummary:
        """The dashboard's view: recent observations and the model's next day."""
        return summarize(await self.since(now - timedelta(hours=3)), now)
