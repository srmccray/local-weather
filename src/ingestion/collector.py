"""Hourly collector (TASK-0011): fetch every due source, archive raw payloads, one DB write.

Each run re-requests a trailing window per station, because NWS publishes reports up
to ~2 h late. The store's upsert is idempotent, so overlap only costs a comparison.
All observations go to Neon in a single ``record_observations`` call: one transaction,
one database wake per hour (ADR-0018, ADR-0024).
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from core.settings import Settings
from forecasts.alert_store import AlertStore
from forecasts.store import ForecastStore
from ingestion.alert_collection import NWS_ALERTS, collect_alerts
from ingestion.archive import PayloadArchive, archive_from_url, archiving
from ingestion.forecast_collection import (
    NWS_FORECAST,
    OPEN_METEO,
    collect_nws_forecast,
    collect_open_meteo,
)
from ingestion.observation_mapping import to_record
from ingestion.outcomes import SourceOutcome
from ingestion.publish import ReadModelSink, publish_read_models, sink_from_url
from ingestion.scheduler_policy import SOURCES, Source, due
from observations.aggregate import ObservationRecord
from observations.store import ObservationStore
from providers.nws import NwsAdapter, build_nws_adapter
from providers.open_meteo import build_open_meteo_adapter

#: Nearest reporting stations for grid SEW/121,92, airports first; C1035 is a 5-minute CWOP site.
STATIONS: tuple[str, ...] = ("K0S9", "KNUW", "KPAE", "C1035")
WINDOW = timedelta(hours=3)
STATION_TIMEOUT_S = 20.0
OBSERVATIONS = "nws-observations"
ARCHIVE_PROVIDER = "nws"
#: Sources this collector knows how to fetch; ``SOURCES`` decides which are due.
COLLECTORS = frozenset({OBSERVATIONS, NWS_FORECAST, OPEN_METEO, NWS_ALERTS})


@dataclass(frozen=True)
class CollectSummary:
    started_at: datetime
    outcomes: tuple[SourceOutcome, ...] = field(default_factory=tuple)
    newest_observed_at: datetime | None = None
    #: Read models written at the end of the run (TASK-0031); empty when nothing was.
    published: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return all(o.status in {"ok", "skipped"} for o in self.outcomes)

    @property
    def rows_written(self) -> int:
        return sum(o.inserted + o.updated for o in self.outcomes)

    def as_dict(self) -> dict[str, Any]:
        return {
            "job": "collect",
            "status": "ok" if self.ok else "degraded",
            "started_at": self.started_at.isoformat(),
            "sources": [
                {
                    "source": o.source,
                    "status": o.status,
                    "inserted": o.inserted,
                    "updated": o.updated,
                    "failed_stations": list(o.failed_stations),
                    **({"error": o.error} if o.error else {}),
                }
                for o in self.outcomes
            ],
            "published": list(self.published),
        }


def utc_now() -> datetime:
    return datetime.now(UTC)


async def _station_window(
    nws: NwsAdapter, station: str, since: datetime
) -> list[ObservationRecord] | BaseException:
    try:
        async with asyncio.timeout(STATION_TIMEOUT_S):
            reports = await nws.observations(station, since)
    except (httpx.HTTPError, TimeoutError, ValueError, KeyError) as error:
        return error
    fetched_at = utc_now()
    return [to_record(report, fetched_at) for report in reports]


async def collect_observations(
    store: ObservationStore, nws: NwsAdapter, archive: PayloadArchive, now: datetime
) -> SourceOutcome:
    since = now - WINDOW
    async with archiving(nws, archive, ARCHIVE_PROVIDER):
        results = await asyncio.gather(*(_station_window(nws, s, since) for s in STATIONS))
    failed = tuple(
        s for s, r in zip(STATIONS, results, strict=True) if isinstance(r, BaseException)
    )
    records = [rec for r in results if not isinstance(r, BaseException) for rec in r]
    if len(failed) == len(STATIONS):
        reasons = "; ".join(
            f"{s}: {type(r).__name__}" for s, r in zip(STATIONS, results, strict=True)
        )
        await store.record_failed_run(OBSERVATIONS, reasons)
        return SourceOutcome(OBSERVATIONS, "failed", failed_stations=failed, error=reasons)
    result = await store.record_observations(OBSERVATIONS, records)
    return SourceOutcome(
        OBSERVATIONS, "partial" if failed else "ok", result.inserted, result.updated, failed
    )


async def collect(
    settings: Settings,
    *,
    store: ObservationStore | None = None,
    archive: PayloadArchive | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
    clock: Callable[[], datetime] = utc_now,
    sources: tuple[Source, ...] = SOURCES,
    open_meteo_transport: httpx.AsyncBaseTransport | None = None,
    read_models: ReadModelSink | None = None,
) -> CollectSummary:
    """Run every due source once.

    Provider failures are reported in the summary. A database failure raises, so the
    scheduler retries the invocation and, after its retries, parks it in the DLQ.
    """
    now = clock()
    owned = store is None
    # The ledger must stamp runs with the same clock that decides due-ness.
    db = store or ObservationStore.from_url(settings.database_url, clock=clock)
    raw = archive or archive_from_url(settings.archive_url)
    outcomes: list[SourceOutcome] = []
    try:
        for source in sources:
            if not due(await db.last_success(source.name), now, source.cadence):
                outcomes.append(SourceOutcome(source.name, "skipped"))
                continue
            if source.name not in COLLECTORS:
                raise ValueError(f"no collector registered for source {source.name!r}")
            forecasts = ForecastStore(db.engine)
            if source.name == OPEN_METEO:
                async with build_open_meteo_adapter(settings, open_meteo_transport) as om:
                    outcomes.append(await collect_open_meteo(db, forecasts, om, raw, now))
                continue
            async with build_nws_adapter(settings, transport) as nws:
                if source.name == OBSERVATIONS:
                    outcomes.append(await collect_observations(db, nws, raw, now))
                elif source.name == NWS_ALERTS:
                    outcomes.append(await collect_alerts(db, AlertStore(db.engine), nws, raw))
                else:
                    outcomes.append(await collect_nws_forecast(db, forecasts, nws, raw))
        newest = await db.newest_observed_at("nws:")
        summary = CollectSummary(now, tuple(outcomes), newest)
        sink = read_models or sink_from_url(settings.read_model_url, settings.distribution_id)
        # Same session as the collection: page views never wake the database (ADR-0018).
        if sink is not None and summary.rows_written > 0:
            published = await publish_read_models(db, sink, STATIONS, now, settings.zone)
            summary = replace(summary, published=published)
    finally:
        if owned:
            await db.dispose()
    return summary
