"""The nightly forecast verification job (TASK-0057): reads stored data, writes scores.

It reads, and never writes, vintages and observations. Scores replace the last run in
``verification_scores``, and ``verification.json`` is published from what was stored,
so the read model and ``GET /api/v1/verification`` always agree. It then chooses the
forecast source per variable from those scores (TASK-0118) into ``forecast_selection``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from almanac.rollups import STATIONS
from analytics.rain_verification import not_scored, rain_pairs, score_rain
from analytics.selection import EXCLUDED, Choice, Newest, scores_from, select
from analytics.store import Run, Scores, VerificationStore
from analytics.verification import (
    LEADS,
    WINDOW_DAYS,
    ForecastPoint,
    days_with_pairs,
    document,
    observed_by_hour,
    pairs,
    score,
)
from forecasts.selection import RAIN_CHANCE, VARIABLES
from forecasts.selection_store import SelectionStore
from forecasts.store import ForecastStore
from forecasts.vintages import Vintage
from ingestion.publish import ReadModelSink
from ingestion.read_models import encode, envelope
from ingestion.rollup import sample
from observations.store import ObservationStore

#: 90 days of airport reports, specials included, stay far below this.
ROWS_PER_STATION = 20_000
READ_MODEL = "verification.json"


@dataclass(frozen=True)
class VerifySummary:
    pairs: int
    rain_pairs: int
    cells: int
    pending: int
    published: bool

    def as_dict(self) -> dict[str, object]:
        return {"job": "verify", "status": "ok", **vars(self)}


def last_valid(vintage: Vintage, variable: str) -> datetime | None:
    """The last hour of ``vintage`` that carries ``variable``."""
    field = "precip_probability_pct" if variable == RAIN_CHANCE else "temperature_c"
    hours = [h.valid_at for h in vintage.hours if getattr(h, field) is not None]
    return max(hours) if hours else None


async def choose_sources(db: ObservationStore, doc: dict[str, Any], now: datetime) -> list[Choice]:
    """Choose tonight's source per variable from the stored scores (TASK-0118, ADR-0035)."""
    scores = scores_from(doc)
    forecasts = ForecastStore(db.engine)
    keys = sorted({(s.source, s.model) for v in scores.values() for s in v} - EXCLUDED)
    latest = {k: await forecasts.latest(*k) for k in keys}
    selections = SelectionStore(db.engine)
    previous = await selections.current()
    choices = []
    for variable in VARIABLES:
        newest = {
            k: Newest(v.issued_at, end)
            for k, v in latest.items()
            if v is not None and (end := last_valid(v, variable)) is not None
        }
        held = previous.get(variable)
        incumbent = held.key if held is not None and not held.fallback else None
        days = int(doc["window"]["days_with_pairs"])
        choices.append(select(variable, scores[variable], days, newest, incumbent, now))
    await selections.replace([c.pick() for c in choices], now)
    return choices


async def run_verify(
    db: ObservationStore,
    now: datetime,
    zone: ZoneInfo,
    sink: ReadModelSink | None,
    window_days: int = WINDOW_DAYS,
) -> VerifySummary:
    since = now - timedelta(days=window_days)
    # A forecast issued up to the longest lead before the window can verify inside it.
    rows = await ForecastStore(db.engine).verification_points(since - timedelta(hours=max(LEADS)))
    forecasts = [ForecastPoint(*row) for row in rows]
    reports = {
        s: [sample(o) for o in await db.observations_since(s, since, ROWS_PER_STATION)]
        for s in STATIONS
    }
    observed = observed_by_hour(reports, zone)
    scored = [p for p in pairs(forecasts, observed) if since <= p.valid_at <= now]
    cells = score(scored)
    inside = [f for f in forecasts if since <= f.valid_at <= now]
    rain = rain_pairs(inside, observed)
    rain_cells = score_rain(rain.pairs)
    run = Run(
        computed_at=now,
        window_days=window_days,
        window=(since.astimezone(zone).date(), now.astimezone(zone).date()),
        days_with_pairs=days_with_pairs(scored, zone),
        stations=tuple(sorted({p.station for p in scored})),
        rain_not_scored=tuple(not_scored(inside)),
        rain_skipped_hours=rain.skipped,
    )
    store = VerificationStore(db.engine)
    await store.replace(run, Scores(cells, rain_cells))
    stored = await store.latest()
    if stored is not None:
        await choose_sources(db, stored, now)
    doc = await store.latest()
    if sink is not None:
        stored = doc or {"computed_at": now, **document([], run.window, 0, [])}
        await sink.publish({READ_MODEL: encode({**envelope(now, []), **stored})})
    return VerifySummary(
        len(scored),
        len(rain.pairs),
        len(cells) + len(rain_cells),
        sum(c.pending for c in cells) + sum(c.pending for c in rain_cells),
        sink is not None,
    )
