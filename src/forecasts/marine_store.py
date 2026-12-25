"""SQL adapter for marine conditions (TASK-0024): zone text per zone, model hours by time."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from forecasts.marine import MarineHour, MarinePeriod
from forecasts.tables import marine_hours, marine_periods

HOUR_COLUMNS = ("wave_height_m", "wave_period_s", "wave_dir_deg", "sst_c")


def _aware(value: object) -> datetime | None:
    if value is None:
        return None
    moment = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


class MarineStore:
    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine

    async def replace_zone(self, zone: str, periods: Sequence[MarinePeriod]) -> int:
        """Swap in one zone's periods in one transaction; returns how many were written."""
        rows = [
            {
                "zone": zone,
                "number": p.number,
                "name": p.name,
                "text": p.text,
                "issued_at": p.issued_at,
            }
            for p in periods
        ]
        async with self.engine.begin() as conn:
            await conn.execute(sa.delete(marine_periods).where(marine_periods.c.zone == zone))
            if rows:
                await conn.execute(sa.insert(marine_periods), rows)
        return len(rows)

    async def record_hours(self, hours: Sequence[MarineHour]) -> int:
        """Overwrite each hour a model run covers; returns how many hours were new."""
        if not hours:
            return 0
        times = [h.time for h in hours]
        rows = [{"time": h.time, **{c: getattr(h, c) for c in HOUR_COLUMNS}} for h in hours]
        scope = marine_hours.c.time.in_(times)
        async with self.engine.begin() as conn:
            known = {
                _aware(r.time)
                for r in await conn.execute(sa.select(marine_hours.c.time).where(scope))
            }
            await conn.execute(sa.delete(marine_hours).where(scope))
            await conn.execute(sa.insert(marine_hours), rows)
        return len(set(times) - known)

    async def newest_issued_at(self) -> datetime | None:
        async with self.engine.connect() as conn:
            value = (
                await conn.execute(sa.select(sa.func.max(marine_periods.c.issued_at)))
            ).scalar()
        return _aware(value)

    async def zones(self) -> dict[str, list[MarinePeriod]]:
        query = sa.select(marine_periods).order_by(marine_periods.c.zone, marine_periods.c.number)
        async with self.engine.connect() as conn:
            rows = (await conn.execute(query)).all()
        out: dict[str, list[MarinePeriod]] = {}
        for r in rows:
            out.setdefault(r.zone, []).append(
                MarinePeriod(r.zone, r.number, r.name, r.text, _aware(r.issued_at))
            )
        return out

    async def hours(self, start: datetime) -> list[MarineHour]:
        query = (
            sa.select(marine_hours)
            .where(marine_hours.c.time >= start)
            .order_by(marine_hours.c.time)
        )
        async with self.engine.connect() as conn:
            rows = (await conn.execute(query)).all()
        return [
            MarineHour(_aware(r.time) or start, *(getattr(r, c) for c in HOUR_COLUMNS))
            for r in rows
        ]
