"""Verification scores in Postgres (TASK-0057, TASK-0058): each run replaces the last.

Rows are keyed by source, model, lead and metric:
- temperature: ``mae_c``, ``bias_c``
- rain: ``brier``, ``skill`` (absent when undefined), ``wet``
- lead 0: ``rain_not_scored``, one row per source and model without a PoP
- source and model ``*``: ``rain_skipped``, the count of hours without a rain report

The document also carries ``selection``, the chosen source per variable (TASK-0118).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from analytics.rain_verification import RainCell, rain_rows, rank_rain
from analytics.tables import verification_scores
from analytics.verification import Cell, document, rank
from forecasts.selection import selection_doc
from forecasts.selection_store import SelectionStore

TEMPERATURE = ("mae_c", "bias_c")
NOT_SCORED = "rain_not_scored"
SKIPPED = "rain_skipped"
ANY = "*"


@dataclass(frozen=True)
class Run:
    computed_at: datetime
    window_days: int
    window: tuple[date, date]
    days_with_pairs: int
    stations: tuple[str, ...]
    rain_not_scored: tuple[tuple[str, str], ...] = ()
    rain_skipped_hours: int = 0


@dataclass(frozen=True)
class Scores:
    temperature: Sequence[Cell]
    rain: Sequence[RainCell] = field(default_factory=tuple)


def _rows(scores: Scores, run: Run) -> list[tuple[str, str, int, str, float, int]]:
    rows = [
        (c.source, c.model, c.lead_h, metric, getattr(c, metric), c.n)
        for c in scores.temperature
        for metric in TEMPERATURE
    ]
    for r in scores.rain:
        rows.append((r.source, r.model, r.lead_h, "brier", r.brier, r.n))
        rows.append((r.source, r.model, r.lead_h, "wet", float(r.wet), r.n))
        if r.skill is not None:
            rows.append((r.source, r.model, r.lead_h, "skill", r.skill, r.n))
    rows += [(s, m, 0, NOT_SCORED, 0.0, 0) for s, m in run.rain_not_scored]
    rows.append((ANY, ANY, 0, SKIPPED, float(run.rain_skipped_hours), 0))
    return rows


class VerificationStore:
    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine

    async def replace(self, run: Run, scores: Scores) -> None:
        """Store ``scores`` as the only run."""
        common = {
            "computed_at": run.computed_at,
            "window_days": run.window_days,
            "window_start": run.window[0],
            "window_end": run.window[1],
            "days_with_pairs": run.days_with_pairs,
            "stations": ",".join(run.stations),
        }
        rows = [
            {"source": s, "model": m, "lead_h": lead, "metric": metric, "value": v, "n": n} | common
            for s, m, lead, metric, v, n in _rows(scores, run)
        ]
        async with self.engine.begin() as conn:
            await conn.execute(verification_scores.delete())
            await conn.execute(verification_scores.insert(), rows)

    async def latest(self) -> dict[str, Any] | None:
        """The stored run in the ``verification.json`` shape, or ``None`` before any run."""
        t = verification_scores.c
        async with self.engine.connect() as conn:
            rows = list(
                await conn.execute(
                    sa.select(verification_scores).order_by(t.source, t.model, t.lead_h)
                )
            )
        if not rows:
            return None
        temperature: dict[tuple[str, str, int], dict[str, Any]] = {}
        rain: dict[tuple[str, str, int], dict[str, Any]] = {}
        not_scored, skipped = [], 0
        for r in rows:
            key = (r.source, r.model, r.lead_h)
            if r.metric in TEMPERATURE:
                temperature.setdefault(key, {"n": r.n})[r.metric] = r.value
            elif r.metric == NOT_SCORED:
                not_scored.append((r.source, r.model))
            elif r.metric == SKIPPED:
                skipped = int(r.value)
            else:
                rain.setdefault(key, {"n": r.n})[r.metric] = r.value
        cells = [
            Cell(s, m, lead, v["mae_c"], v["bias_c"], v["n"], None)
            for (s, m, lead), v in temperature.items()
        ]
        rain_cells = [
            RainCell(s, m, lead, v["brier"], v.get("skill"), v["n"], int(v["wet"]), None)
            for (s, m, lead), v in rain.items()
        ]
        head = rows[0]
        doc = document(
            rank(cells),
            (head.window_start, head.window_end),
            head.days_with_pairs,
            [s for s in head.stations.split(",") if s],
            rain_rows(rank_rain(rain_cells)),
            not_scored,
            skipped,
        )
        choices = await SelectionStore(self.engine).current()
        return {"computed_at": head.computed_at, **doc, "selection": selection_doc(choices)}
