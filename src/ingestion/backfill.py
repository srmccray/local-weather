"""History backfill (TASK-0016): resumable, idempotent, time-boxed.

Each source loads in calendar-aligned chunks; every chunk commits its rows and its
``backfill_progress`` together, so an interrupted run resumes after its last chunk.
ERA5's hourly data goes to the raw archive only (``raw/era5-hourly/<year>.json.gz``),
never into Neon (ADR-0018).
"""

from __future__ import annotations

import asyncio
import gzip
import json
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

import httpx

from almanac import history
from almanac.garden import season_start
from almanac.history_store import HistoryStore
from almanac.hourly_store import HourlyStore
from core.settings import Settings
from ingestion.archive import PayloadArchive
from ingestion.backfill_plan import Span, chunks, remaining
from providers.history import AcisAdapter, Era5Adapter, build_acis_adapter, build_era5_adapter

ERA5, COUPEVILLE, COCORAHS = "era5", "acis-coupeville", "cocorahs-greenbank"
ERA5_HOURLY = "era5-hourly"
COUPEVILLE_SID, COCORAHS_SID = "USC00451783", "US1WAIS0022"
COUPEVILLE_ELEMS = ["maxt", "mint", "pcpn", "snow"]
CHUNK_YEARS = 10
#: ERA5 runs about five days behind; stop a week back so no row is filled with nulls.
ERA5_LAG = timedelta(days=7)
#: The Lambda shares the API's 90 s timeout; stop starting chunks after this.
LAMBDA_BUDGET_S = 60.0
ERRORS = (httpx.HTTPError, TimeoutError, ValueError, KeyError, TypeError)


def _reason(error: BaseException) -> str:
    return f"{type(error).__name__}: {error}"


def spans(today: date) -> tuple[Span, ...]:
    return (
        Span(ERA5, date(1940, 1, 1), today - ERA5_LAG),
        Span(COUPEVILLE, date(1895, 11, 1), date(2020, 8, 31)),  # the station closed
        Span(COCORAHS, date(2011, 7, 1), today - timedelta(days=1)),
    )


@dataclass
class SourceProgress:
    source: str
    status: str = "ok"  # "ok", "partial", "failed" or "complete"
    rows: int = 0
    completed_through: date | None = None
    error: str | None = None


@dataclass
class BackfillSummary:
    sources: list[SourceProgress] = field(default_factory=list)

    @property
    def status(self) -> str:
        states = {s.status for s in self.sources}
        return "failed" if "failed" in states else "partial" if "partial" in states else "ok"

    def as_dict(self) -> dict[str, Any]:
        return {
            "job": "backfill",
            "status": self.status,
            "sources": [
                {
                    "source": s.source,
                    "status": s.status,
                    "rows": s.rows,
                    "completed_through": s.completed_through.isoformat()
                    if s.completed_through
                    else None,
                    **({"error": s.error} if s.error else {}),
                }
                for s in self.sources
            ],
        }


async def _era5_chunk(
    era5: Era5Adapter, raw: PayloadArchive, start: date, end: date, pace_s: float
) -> list[history.DailyRecord]:
    records = history.parse_era5(await era5.daily(start, end))
    for year in range(start.year, end.year + 1):
        # Open-Meteo weighs a year of hourly data as about ten calls; pacing keeps a long
        # load under its per-minute limit.
        await asyncio.sleep(pace_s)
        first, last = max(start, date(year, 1, 1)), min(end, date(year, 12, 31))
        payload = await era5.hourly(first, last)
        await raw.put(
            f"raw/era5-hourly/{year}.json.gz", gzip.compress(json.dumps(payload).encode())
        )
    return records


async def fill_chill_hours(era5: Era5Adapter, store: HourlyStore, today: date) -> SourceProgress:
    """ERA5 hourly temperature since the latest November 1, from the last stored day on
    (TASK-0082). Hours still inside ERA5's lag are null and are fetched again next run."""
    progress = SourceProgress(ERA5_HOURLY)
    last = await store.through(ERA5)
    begin = max(season_start(today), last.date()) if last else season_start(today)
    try:
        rows = history.parse_era5_hourly(await era5.hourly(begin, today))
    except ERRORS as error:
        progress.status, progress.error = "failed", _reason(error)
        return progress
    await store.record(ERA5, rows)
    progress.rows = sum(1 for t, _ in rows if last is None or t > last)
    progress.completed_through = max(t for t, _ in rows).date() if rows else None
    progress.status = "ok"
    return progress


async def _acis_chunk(
    acis: AcisAdapter, source: str, start: date, end: date
) -> list[history.DailyRecord]:
    if source == COUPEVILLE:
        payload = await acis.daily(COUPEVILLE_SID, start, end, COUPEVILLE_ELEMS)
        return history.parse_acis(payload, source, COUPEVILLE_SID, COUPEVILLE_ELEMS)
    payload = await acis.daily(COCORAHS_SID, start, end, ["pcpn"])
    return history.parse_acis(payload, source, COCORAHS_SID, ["pcpn"])


async def backfill(
    settings: Settings,
    store: HistoryStore,
    raw: PayloadArchive,
    today: date,
    *,
    until: date | None = None,
    only: str | None = None,
    budget_s: float | None = None,
    pace_s: float = 0.0,
    transports: Mapping[str, httpx.AsyncBaseTransport] | None = None,
    monotonic: Callable[[], float] = time.monotonic,
) -> BackfillSummary:
    """Load every source's missing range; ``budget_s`` stops before the next chunk."""
    fakes = transports or {}
    started = monotonic()
    summary = BackfillSummary()
    async with (
        build_era5_adapter(settings, fakes.get("era5")) as era5,
        build_acis_adapter(settings, fakes.get("acis")) as acis,
    ):
        if only in (None, COUPEVILLE) and not await store.has_normals(COUPEVILLE_SID):
            try:
                payload = await acis.normals(COUPEVILLE_SID)
                await store.record_normals(history.parse_normals(payload, COUPEVILLE_SID))
            except ERRORS as error:
                failed = SourceProgress("acis-normals", "failed")
                failed.error = f"{type(error).__name__}: {error}"
                summary.sources.append(failed)
        for span in spans(today):
            if only is not None and span.source != only:
                continue
            progress = SourceProgress(
                span.source, completed_through=await store.completed_through(span.source)
            )
            summary.sources.append(progress)
            todo = remaining(span, progress.completed_through, until)
            if todo is None:
                progress.status = "complete" if (until is None or until >= span.end) else "ok"
                continue
            for start, end in chunks(todo[0], todo[1], CHUNK_YEARS):
                if budget_s is not None and monotonic() - started > budget_s:
                    progress.status = "partial"
                    break
                try:
                    if span.source == ERA5:
                        records = await _era5_chunk(era5, raw, start, end, pace_s)
                    else:
                        records = await _acis_chunk(acis, span.source, start, end)
                except httpx.HTTPStatusError as error:
                    if error.response.status_code != 429:
                        progress.status, progress.error = "failed", _reason(error)
                        break
                    host = error.request.url.host
                    progress.status = "partial"
                    progress.error = f"rate limited by {host}; rerun later to resume"
                    break
                except ERRORS as error:
                    progress.status, progress.error = "failed", _reason(error)
                    break
                progress.rows += await store.record(span.source, records, end)
                progress.completed_through = end
        # Only on the open-ended daily run: a bounded load of old years has no season to fill.
        if until is None and only in (None, ERA5, ERA5_HOURLY):
            summary.sources.append(await fill_chill_hours(era5, HourlyStore(store.engine), today))
    return summary
