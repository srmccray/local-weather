"""Verification scores in Postgres (TASK-0057): each run replaces the last."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from analytics.tables import verification_scores
from analytics.verification import Cell, document, rank

METRICS = ("mae_c", "bias_c")


@dataclass(frozen=True)
class Run:
    computed_at: datetime
    window_days: int
    window: tuple[date, date]
    days_with_pairs: int
    stations: tuple[str, ...]


class VerificationStore:
    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine

    async def replace(self, run: Run, cells: Sequence[Cell]) -> None:
        """Store ``cells`` as the only run."""
        rows = [
            {
                "source": c.source,
                "model": c.model,
                "lead_h": c.lead_h,
                "metric": metric,
                "value": getattr(c, metric),
                "n": c.n,
                "computed_at": run.computed_at,
                "window_days": run.window_days,
                "window_start": run.window[0],
                "window_end": run.window[1],
                "days_with_pairs": run.days_with_pairs,
                "stations": ",".join(run.stations),
            }
            for c in cells
            for metric in METRICS
        ]
        async with self.engine.begin() as conn:
            await conn.execute(verification_scores.delete())
            if rows:
                await conn.execute(verification_scores.insert(), rows)

    async def latest(self) -> dict[str, Any] | None:
        """The stored run in the ``verification.json`` shape, or ``None`` before any run."""
        async with self.engine.connect() as conn:
            rows = list(
                await conn.execute(
                    sa.select(verification_scores).order_by(
                        verification_scores.c.source,
                        verification_scores.c.model,
                        verification_scores.c.lead_h,
                    )
                )
            )
        if not rows:
            return None
        values: dict[tuple[str, str, int], dict[str, Any]] = {}
        for r in rows:
            key = (r.source, r.model, r.lead_h)
            values.setdefault(key, {"n": r.n})[r.metric] = r.value
        cells = [
            Cell(s, m, lead, v["mae_c"], v["bias_c"], v["n"], None)
            for (s, m, lead), v in values.items()
        ]
        head = rows[0]
        stations = [s for s in head.stations.split(",") if s]
        doc = document(
            rank(cells), (head.window_start, head.window_end), head.days_with_pairs, stations
        )
        return {"computed_at": head.computed_at, **doc}
