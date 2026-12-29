"""The chosen forecast sources in Postgres (TASK-0118): one row per variable."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from forecasts.selection import Pick
from forecasts.tables import forecast_selection


class SelectionStore:
    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine

    async def current(self) -> dict[str, Pick]:
        """Last night's pick per variable; a variable never chosen is absent."""
        async with self.engine.connect() as conn:
            rows = list(await conn.execute(sa.select(forecast_selection)))
        return {
            r.variable: Pick(r.variable, r.source, r.model, r.bias_c, r.reason, r.fallback)
            for r in rows
        }

    async def replace(self, picks: Sequence[Pick], chosen_at: datetime) -> None:
        rows = [{**vars(p), "chosen_at": chosen_at} for p in picks]
        async with self.engine.begin() as conn:
            await conn.execute(forecast_selection.delete())
            if rows:
                await conn.execute(forecast_selection.insert(), rows)
