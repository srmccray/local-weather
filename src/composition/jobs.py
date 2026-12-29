"""Scheduled jobs invoked by EventBridge Scheduler with ``{"job": "<name>"}`` (TASK-0006).

``collect`` (TASK-0011) is the hourly collector. ``heartbeat`` lets an operator
exercise the scheduled path with ``aws lambda invoke`` without touching (or waking)
the database.
"""

from __future__ import annotations

import asyncio
import json
import os
from collections.abc import Callable, Coroutine, Mapping
from datetime import UTC, datetime
from typing import Any

from almanac.history_store import HistoryStore
from almanac.tide_store import TideStore
from composition.verify_job import run_verify
from core.settings import Settings
from forecasts.store import ForecastStore, PruneResult
from ingestion.alert_poll import poll_alerts
from ingestion.archive import archive_from_url
from ingestion.backfill import LAMBDA_BUDGET_S, BackfillSummary
from ingestion.backfill import backfill as run_backfill
from ingestion.collector import collect as run_collector
from ingestion.nowcast_job import run_nowcast
from ingestion.publish import sink_from_url
from ingestion.run_metrics import emf_document
from observations.store import ObservationStore

Job = Callable[[Settings, Mapping[str, Any]], Mapping[str, Any]]


class UnknownJobError(LookupError):
    """Raised so a mis-targeted schedule fails loudly (and lands in its DLQ)."""


def heartbeat(settings: Settings, _event: Mapping[str, Any]) -> Mapping[str, Any]:
    return {"job": "heartbeat", "status": "ok", "version": settings.app_version}


def run_on_container_loop[T](coroutine: Coroutine[Any, Any, T]) -> T:
    """Run on the thread's persistent loop, the one Mangum uses for HTTP events.

    ``asyncio.run`` would close the loop and unset it, and every later HTTP request in
    the same warm container would then fail in Mangum's ``asyncio.get_event_loop()``.
    """
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coroutine)


def collect(settings: Settings, event: Mapping[str, Any]) -> Mapping[str, Any]:
    """The hourly run, or with ``"catch_up": true`` the :05 catch-up (TASK-0109)."""
    catch_up = event.get("catch_up") is True
    summary = run_on_container_loop(run_collector(settings, catch_up=catch_up))
    document = emf_document(
        function_name=os.environ.get("AWS_LAMBDA_FUNCTION_NAME", "local"),
        ok=summary.ok,
        rows_written=summary.rows_written,
        newest_observed_at=summary.newest_observed_at,
        now=summary.started_at,
        history_overdue_days=summary.history_overdue_days,
    )
    print(json.dumps(document, separators=(",", ":")), flush=True)  # EMF -> CloudWatch metrics
    return summary.as_dict()


def prune(settings: Settings, _event: Mapping[str, Any]) -> Mapping[str, Any]:
    """Daily compaction (TASK-0034, TASK-0014): its own invocation, so one wake a day."""

    async def go() -> tuple[PruneResult, int]:
        store = ObservationStore.from_url(settings.database_url)
        now = datetime.now(UTC)
        try:
            result = await ForecastStore(store.engine).prune(now)
            return result, await TideStore(store.engine).thin(now)
        finally:
            await store.dispose()

    result, levels_thinned = run_on_container_loop(go())
    return {
        "job": "prune",
        "status": "ok",
        "hours_deleted": result.hours_deleted,
        "vintages_deleted": result.vintages_deleted,
        "water_levels_thinned": levels_thinned,
    }


def alerts(settings: Settings, _event: Mapping[str, Any]) -> Mapping[str, Any]:
    """The 15-minute alert poller (TASK-0033): no database work unless alerts changed."""
    return run_on_container_loop(poll_alerts(settings)).as_dict()


def nowcast(settings: Settings, _event: Mapping[str, Any]) -> Mapping[str, Any]:
    """The 15-minute rain nowcast (TASK-0088): Open-Meteo only, no database."""
    return run_on_container_loop(run_nowcast(settings)).as_dict()


def backfill(settings: Settings, _event: Mapping[str, Any]) -> Mapping[str, Any]:
    """Daily history top-up (TASK-0016); resumes and stops within the Lambda budget."""

    async def go() -> BackfillSummary:
        store = ObservationStore.from_url(settings.database_url)
        try:
            return await run_backfill(
                settings,
                HistoryStore(store.engine),
                archive_from_url(settings.archive_url),
                datetime.now(UTC).date(),
                budget_s=LAMBDA_BUDGET_S,
            )
        finally:
            await store.dispose()

    return run_on_container_loop(go()).as_dict()


def verify(settings: Settings, _event: Mapping[str, Any]) -> Mapping[str, Any]:
    """Nightly forecast verification (TASK-0057): reads stored data only, one wake a day."""

    async def go() -> Mapping[str, Any]:
        store = ObservationStore.from_url(settings.database_url)
        try:
            sink = sink_from_url(settings.read_model_url, settings.distribution_id)
            summary = await run_verify(store, datetime.now(UTC), settings.zone, sink)
            return summary.as_dict()
        finally:
            await store.dispose()

    return run_on_container_loop(go())


JOBS: dict[str, Job] = {
    "heartbeat": heartbeat,
    "collect": collect,
    "prune": prune,
    "alerts": alerts,
    "nowcast": nowcast,
    "backfill": backfill,
    "verify": verify,
}


def is_job_event(event: object) -> bool:
    return isinstance(event, Mapping) and "job" in event and "requestContext" not in event


def run_job(settings: Settings, event: Mapping[str, Any]) -> Mapping[str, Any]:
    name = str(event.get("job", ""))
    job = JOBS.get(name)
    if job is None:
        raise UnknownJobError(f"unknown job {name!r}; registered: {sorted(JOBS)}")
    return job(settings, event)
