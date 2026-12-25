"""SQL adapter for the NWS narrative periods (TASK-0019): replace-all, read in order."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import fields
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from forecasts.periods import NarrativePeriod
from forecasts.tables import forecast_periods


def _aware(value: object) -> datetime | None:
    if value is None:
        return None
    moment = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


COLUMNS = tuple(f.name for f in fields(NarrativePeriod))
TIMES = ("start", "end", "issued_at")


class PeriodStore:
    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine

    async def replace(self, periods: Sequence[NarrativePeriod]) -> int:
        """Swap in one fetch's periods in one transaction; returns how many were written."""
        async with self.engine.begin() as conn:
            await conn.execute(sa.delete(forecast_periods))
            if periods:
                await conn.execute(
                    sa.insert(forecast_periods),
                    [{c: getattr(p, c) for c in COLUMNS} for p in periods],
                )
        return len(periods)

    async def latest(self) -> list[NarrativePeriod]:
        async with self.engine.connect() as conn:
            rows = (await conn.execute(sa.select(forecast_periods).order_by("number"))).mappings()
            return [NarrativePeriod(**_values(r)) for r in rows]


def _values(row: Any) -> dict[str, Any]:
    return {c: (_aware(row[c]) if c in TIMES else row[c]) for c in COLUMNS}
