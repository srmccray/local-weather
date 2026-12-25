"""SQL adapter for tides (TASK-0014): idempotent writes, reads and 6-minute thinning."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from almanac.tables import tide_extremes, water_levels
from almanac.tides import KING_YEAR, SERIES, TideEvent, TideSnapshot, WaterLevel, snapshot

#: Greenbank, Whidbey Island: harmonic predictions about 2 km from the town point.
GREENBANK = "9447883"
#: Port Townsend: the nearest station with an observed water level, for surge.
PORT_TOWNSEND = "9444900"

#: Water levels older than this keep only the top-of-hour points.
FULL_RESOLUTION = timedelta(days=30)


class TideStore:
    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine

    async def _write(self, table: sa.Table, station: str, rows: list[dict[str, object]]) -> int:
        """Replace rows by ``(station, time)``; return how many keys are new."""
        if not rows:
            return 0
        times = [r["time"] for r in rows]
        key = sa.and_(table.c.station == station, table.c.time.in_(times))
        async with self.engine.begin() as conn:
            known = len((await conn.scalars(sa.select(table.c.time).where(key))).all())
            await conn.execute(table.delete().where(key))
            await conn.execute(table.insert(), [{"station": station, **r} for r in rows])
        return len(rows) - known

    async def record_extremes(self, station: str, events: Sequence[TideEvent]) -> int:
        rows = [{"time": e.time, "kind": e.kind, "height_m": e.height_m} for e in events]
        return await self._write(tide_extremes, station, rows)

    async def record_levels(self, station: str, levels: Sequence[WaterLevel]) -> int:
        rows = [
            {"time": w.time, "observed_m": w.observed_m, "predicted_m": w.predicted_m}
            for w in levels
        ]
        return await self._write(water_levels, station, rows)

    async def extremes(self, station: str, start: datetime, end: datetime) -> list[TideEvent]:
        query = (
            sa.select(tide_extremes)
            .where(tide_extremes.c.station == station)
            .where(tide_extremes.c.time >= start, tide_extremes.c.time < end)
            .order_by(tide_extremes.c.time)
        )
        async with self.engine.connect() as conn:
            rows = (await conn.execute(query)).all()
        return [TideEvent(r.time, r.height_m, r.kind) for r in rows]

    async def levels(self, station: str, since: datetime) -> list[WaterLevel]:
        query = (
            sa.select(water_levels)
            .where(water_levels.c.station == station, water_levels.c.time >= since)
            .order_by(water_levels.c.time)
        )
        async with self.engine.connect() as conn:
            rows = (await conn.execute(query)).all()
        return [WaterLevel(r.time, r.observed_m, r.predicted_m) for r in rows]

    async def newest_level_at(self, station: str) -> datetime | None:
        query = sa.select(sa.func.max(water_levels.c.time)).where(water_levels.c.station == station)
        async with self.engine.connect() as conn:
            newest: datetime | None = await conn.scalar(query)
        return newest

    async def snapshot(self, now: datetime, days: int) -> TideSnapshot:
        # A year ahead, for the king-tide threshold; ``snapshot`` keeps ``days`` of them.
        events = await self.extremes(GREENBANK, now, now + max(timedelta(days=days), KING_YEAR))
        levels = await self.levels(PORT_TOWNSEND, now - SERIES)
        return snapshot(GREENBANK, events, PORT_TOWNSEND, levels, now, days)

    async def thin(self, now: datetime) -> int:
        """Drop off-the-hour water levels older than 30 days; return rows deleted."""
        cutoff = now - FULL_RESOLUTION
        async with self.engine.connect() as conn:
            old = (
                await conn.execute(
                    sa.select(water_levels.c.station, water_levels.c.time).where(
                        water_levels.c.time < cutoff
                    )
                )
            ).all()
        doomed = [(r.station, r.time) for r in old if r.time.minute != 0]
        if not doomed:
            return 0
        async with self.engine.begin() as conn:
            for station, time in doomed:
                await conn.execute(
                    water_levels.delete().where(
                        water_levels.c.station == station, water_levels.c.time == time
                    )
                )
        return len(doomed)
