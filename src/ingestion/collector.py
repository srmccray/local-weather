"""Hourly collector (TASK-0011): fetch every due source, archive raw payloads, one DB write.

Each run re-requests a trailing window per station, because NWS publishes reports up
to ~2 h late. The store's upsert is idempotent, so overlap only costs a comparison.
All observations go to Neon in a single ``record_observations`` call: one transaction,
one database wake per hour (ADR-0018, ADR-0024).
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from almanac.history_store import HistoryStore
from almanac.kp_store import KpStore
from almanac.tide_store import TideStore
from core.settings import Settings
from forecasts.alert_store import AlertStore
from forecasts.marine_store import MarineStore
from forecasts.period_store import PeriodStore
from forecasts.store import ForecastStore
from ingestion.air_collection import (
    AIRNOW,
    OPEN_METEO_AIR,
    collect_airnow,
    collect_open_meteo_air,
)
from ingestion.alarm_sink import AlarmSink, alarm_sink_from_arn
from ingestion.alert_collection import NWS_ALERTS, collect_alerts
from ingestion.archive import PayloadArchive, archive_from_url, archiving
from ingestion.failure_alarms import ALARM_WINDOW, LedgerRow, alarm_for
from ingestion.forecast_collection import (
    NWS_FORECAST,
    OPEN_METEO,
    collect_nws_forecast,
    collect_open_meteo,
)
from ingestion.kp_collection import SWPC_KP, collect_kp
from ingestion.marine_collection import (
    NWS_MARINE,
    OPEN_METEO_MARINE,
    collect_marine_text,
    collect_open_meteo_marine,
)
from ingestion.observation_mapping import to_record
from ingestion.outcomes import SourceOutcome
from ingestion.publish import ReadModelSink, publish_read_models, sink_from_url
from ingestion.rollup import roll_up_recent
from ingestion.scheduler_policy import Source, catch_up_due, due, sources_for
from ingestion.tide_collection import (
    COOPS_TIDES,
    COOPS_WATER_LEVEL,
    collect_tides,
    collect_water_levels,
)
from observations.aggregate import ObservationRecord
from observations.air_store import AirStore
from observations.store import ObservationStore
from providers.air_quality import build_airnow_adapter, build_open_meteo_air_adapter
from providers.coops import build_coops_adapter
from providers.marine import build_open_meteo_marine_adapter
from providers.nws import NwsAdapter, build_nws_adapter
from providers.open_meteo import build_open_meteo_adapter
from providers.retry import RunBudget, classify, current_budget, describe, status_of
from providers.swpc import build_swpc_adapter

#: Nearest reporting stations for grid SEW/121,92, airports first; C1035 is a 5-minute CWOP site.
STATIONS: tuple[str, ...] = ("K0S9", "KNUW", "KPAE", "C1035")
WINDOW = timedelta(hours=3)
STATION_TIMEOUT_S = 20.0
OBSERVATIONS = "nws-observations"
ARCHIVE_PROVIDER = "nws"


@dataclass(frozen=True)
class CollectSummary:
    started_at: datetime
    outcomes: tuple[SourceOutcome, ...] = field(default_factory=tuple)
    newest_observed_at: datetime | None = None
    #: Read models written at the end of the run (TASK-0031); empty when nothing was.
    published: tuple[str, ...] = ()
    #: History days past the ERA5 lag with no usable temperature (TASK-0051); ``None``
    #: when nothing was published.
    history_overdue_days: int | None = None
    #: The :05 catch-up for sources whose newest run failed (TASK-0109).
    catch_up: bool = False

    @property
    def ok(self) -> bool:
        return all(o.status in {"ok", "skipped"} for o in self.outcomes)

    @property
    def rows_written(self) -> int:
        return sum(o.inserted + o.updated for o in self.outcomes)

    def as_dict(self) -> dict[str, Any]:
        return {
            "job": "collect",
            **({"catch_up": True} if self.catch_up else {}),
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
        errors = [r for r in results if isinstance(r, BaseException)]
        reasons = "; ".join(
            f"{s}: {describe(r)}"
            for s, r in zip(STATIONS, results, strict=True)
            if isinstance(r, BaseException)
        )
        first = errors[0]
        await store.record_failed_run(OBSERVATIONS, reasons, classify(first), status_of(first))
        return SourceOutcome(OBSERVATIONS, "failed", failed_stations=failed, error=reasons)
    result = await store.record_observations(OBSERVATIONS, records)
    return SourceOutcome(
        OBSERVATIONS, "partial" if failed else "ok", result.inserted, result.updated, failed
    )


@dataclass(frozen=True)
class RunContext:
    """What one source run needs: the run's stores, archive, clock and fake transports."""

    settings: Settings
    db: ObservationStore
    raw: PayloadArchive
    now: datetime
    #: Provider name (``nws``, ``open-meteo``, ``coops``, ...) -> a test transport.
    transports: Mapping[str, httpx.AsyncBaseTransport]

    def transport(self, provider: str) -> httpx.AsyncBaseTransport | None:
        return self.transports.get(provider)


async def run_observations(ctx: RunContext) -> SourceOutcome:
    async with build_nws_adapter(ctx.settings, ctx.transport("nws")) as nws:
        return await collect_observations(ctx.db, nws, ctx.raw, ctx.now)


async def run_nws_forecast(ctx: RunContext) -> SourceOutcome:
    async with build_nws_adapter(ctx.settings, ctx.transport("nws")) as nws:
        return await collect_nws_forecast(
            ctx.db, ForecastStore(ctx.db.engine), nws, ctx.raw, PeriodStore(ctx.db.engine)
        )


async def run_alerts(ctx: RunContext) -> SourceOutcome:
    async with build_nws_adapter(ctx.settings, ctx.transport("nws")) as nws:
        return await collect_alerts(ctx.db, AlertStore(ctx.db.engine), nws, ctx.raw)


async def run_open_meteo(ctx: RunContext) -> SourceOutcome:
    async with build_open_meteo_adapter(ctx.settings, ctx.transport("open-meteo")) as om:
        forecasts = ForecastStore(ctx.db.engine)
        return await collect_open_meteo(ctx.db, forecasts, om, ctx.raw, ctx.now)


async def run_tides(ctx: RunContext) -> SourceOutcome:
    async with build_coops_adapter(ctx.settings, ctx.transport("coops")) as coops:
        return await collect_tides(ctx.db, TideStore(ctx.db.engine), coops, ctx.raw, ctx.now)


async def run_water_levels(ctx: RunContext) -> SourceOutcome:
    async with build_coops_adapter(ctx.settings, ctx.transport("coops")) as coops:
        store = TideStore(ctx.db.engine)
        return await collect_water_levels(ctx.db, store, coops, ctx.raw, ctx.now)


async def run_open_meteo_air(ctx: RunContext) -> SourceOutcome:
    async with build_open_meteo_air_adapter(ctx.settings, ctx.transport("air")) as om:
        return await collect_open_meteo_air(ctx.db, AirStore(ctx.db.engine), om, ctx.raw)


async def run_airnow(ctx: RunContext) -> SourceOutcome:
    async with build_airnow_adapter(ctx.settings, ctx.transport("air")) as airnow:
        return await collect_airnow(ctx.db, AirStore(ctx.db.engine), airnow, ctx.raw)


async def run_marine_text(ctx: RunContext) -> SourceOutcome:
    async with build_nws_adapter(ctx.settings, ctx.transport("nws")) as nws:
        return await collect_marine_text(ctx.db, MarineStore(ctx.db.engine), nws, ctx.raw)


async def run_open_meteo_marine(ctx: RunContext) -> SourceOutcome:
    transport = ctx.transport("marine")
    async with build_open_meteo_marine_adapter(ctx.settings, transport) as om:
        return await collect_open_meteo_marine(ctx.db, MarineStore(ctx.db.engine), om, ctx.raw)


async def run_kp(ctx: RunContext) -> SourceOutcome:
    async with build_swpc_adapter(ctx.settings, ctx.transport("swpc")) as swpc:
        return await collect_kp(ctx.db, KpStore(ctx.db.engine), swpc, ctx.raw, ctx.now)


#: Every source this collector knows how to fetch; ``SOURCES`` decides which are due.
COLLECTORS: Mapping[str, Callable[[RunContext], Awaitable[SourceOutcome]]] = {
    OBSERVATIONS: run_observations,
    NWS_FORECAST: run_nws_forecast,
    OPEN_METEO: run_open_meteo,
    NWS_ALERTS: run_alerts,
    COOPS_TIDES: run_tides,
    COOPS_WATER_LEVEL: run_water_levels,
    OPEN_METEO_AIR: run_open_meteo_air,
    AIRNOW: run_airnow,
    NWS_MARINE: run_marine_text,
    OPEN_METEO_MARINE: run_open_meteo_marine,
    SWPC_KP: run_kp,
}


async def raise_alarms(
    db: ObservationStore, outcomes: list[SourceOutcome], sink: AlarmSink | None
) -> None:
    """Send the alarm or recovery for each source that ran (TASK-0110). A failed send is
    logged by type only and never fails the collection."""
    if sink is None:
        return
    for outcome in outcomes:
        if outcome.status == "skipped":
            continue
        runs = await db.newest_runs(outcome.source, ALARM_WINDOW)
        rows = [LedgerRow(r.status, r.error_class, r.http_status) for r in runs]
        message = alarm_for(outcome.source, rows)
        if message is None:
            continue
        try:
            sink.send(message)
        except Exception as error:  # noqa: BLE001 - an alarm must not fail the run
            print(f"alarm not sent for {outcome.source}: {describe(error)}", flush=True)


async def collect(
    settings: Settings,
    *,
    store: ObservationStore | None = None,
    archive: PayloadArchive | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
    clock: Callable[[], datetime] = utc_now,
    sources: tuple[Source, ...] | None = None,
    open_meteo_transport: httpx.AsyncBaseTransport | None = None,
    read_models: ReadModelSink | None = None,
    transports: Mapping[str, httpx.AsyncBaseTransport] | None = None,
    budget: RunBudget | None = None,
    catch_up: bool = False,
    alarms: AlarmSink | None = None,
) -> CollectSummary:
    """Run every due source once.

    Provider failures are reported in the summary. A database failure raises, so the
    scheduler retries the invocation and, after its retries, parks it in the DLQ.
    Transient provider errors are retried within ``budget`` (ADR-0033 §1, §2). With
    ``catch_up``, only sources whose newest run failed are run (ADR-0033 §4). A third
    failure in a row, and the recovery after it, go to ``alarms`` (ADR-0033 §5).
    """
    now = clock()
    owned = store is None
    # The ledger must stamp runs with the same clock that decides due-ness.
    db = store or ObservationStore.from_url(settings.database_url, clock=clock)
    raw = archive or archive_from_url(settings.archive_url)
    fakes = {
        **({"nws": transport} if transport else {}),
        **({"open-meteo": open_meteo_transport} if open_meteo_transport else {}),
        **(transports or {}),
    }
    ctx = RunContext(settings, db, raw, now, fakes)
    outcomes: list[SourceOutcome] = []
    run_budget = budget or RunBudget.starting_now(fixtures=settings.provider_mode == "fixtures")
    token = current_budget.set(run_budget)
    try:
        for source in sources_for(settings) if sources is None else sources:
            last = await db.last_success(source.name)
            ready = (
                catch_up_due(await db.newest_status(source.name), last, now, source.cadence)
                if catch_up
                else due(last, now, source.cadence)
            )
            if not ready:
                outcomes.append(SourceOutcome(source.name, "skipped"))
                continue
            runner = COLLECTORS.get(source.name)
            if runner is None:
                raise ValueError(f"no collector registered for source {source.name!r}")
            mark = run_budget.mark()
            outcome = await runner(ctx)
            outcomes.append(outcome)
            # Attempts and the last status go on the source's ledger row (TASK-0108).
            attempts, status = run_budget.since(mark)
            if attempts > 1 or (outcome.status == "failed" and status is not None):
                await db.annotate_last_run(source.name, attempts, status)
        await raise_alarms(db, outcomes, alarms or alarm_sink_from_arn(settings.alarm_topic_arn))
        if any(o.source == OBSERVATIONS and o.inserted + o.updated for o in outcomes):
            await roll_up_recent(db, HistoryStore(db.engine), now, settings.zone)
        newest = await db.newest_observed_at("nws:")
        summary = CollectSummary(now, tuple(outcomes), newest, catch_up=catch_up)
        sink = read_models or sink_from_url(settings.read_model_url, settings.distribution_id)
        # Same session as the collection: page views never wake the database (ADR-0018).
        if sink is not None and summary.rows_written > 0:
            published, overdue = await publish_read_models(
                db, sink, STATIONS, now, settings.zone, sources_for(settings)
            )
            summary = replace(summary, published=published, history_overdue_days=overdue)
    finally:
        current_budget.reset(token)
        if owned:
            await db.dispose()
    return summary
