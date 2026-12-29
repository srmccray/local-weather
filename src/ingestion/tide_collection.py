"""NOAA CO-OPS sources (TASK-0014): Greenbank extremes daily, Port Townsend levels hourly."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta

import httpx

from almanac import tides
from almanac.tide_store import GREENBANK, PORT_TOWNSEND, TideStore
from ingestion.archive import PayloadArchive, archiving
from ingestion.outcomes import SourceOutcome
from observations.store import ObservationStore
from providers.coops import CoopsAdapter
from providers.retry import classify, describe, status_of

COOPS_TIDES = "coops-tides"
COOPS_WATER_LEVEL = "coops-water-level"
ARCHIVE_PROVIDER = "coops"
#: A year ahead in one request (CO-OPS allows a year of high/low predictions), so the
#: king-tide threshold has the coming year's highs (TASK-0021).
EXTREMES_DAYS = 366
LEVEL_HOURS = 24
FETCH_TIMEOUT_S = 20.0
ERRORS = (httpx.HTTPError, TimeoutError, ValueError, KeyError, TypeError)


async def collect_tides(
    db: ObservationStore, store: TideStore, coops: CoopsAdapter, raw: PayloadArchive, now: datetime
) -> SourceOutcome:
    """The next 366 days of Greenbank high and low tides, rewritten in place each day."""
    started = db.clock()
    begin = now.replace(hour=0, minute=0, second=0, microsecond=0)
    try:
        async with archiving(coops, raw, ARCHIVE_PROVIDER), asyncio.timeout(FETCH_TIMEOUT_S):
            payload = await coops.predictions(GREENBANK, begin, 24 * EXTREMES_DAYS, "hilo")
        events = tides.parse_extremes(payload)
    except ERRORS as error:
        reason = describe(error)
        await db.record_failed_run(COOPS_TIDES, reason, classify(error), status_of(error))
        return SourceOutcome(COOPS_TIDES, "failed", error=reason)
    inserted = await store.record_extremes(GREENBANK, events)
    await db.record_succeeded_run(COOPS_TIDES, started, inserted)
    return SourceOutcome(COOPS_TIDES, "ok", inserted=inserted)


async def collect_water_levels(
    db: ObservationStore, store: TideStore, coops: CoopsAdapter, raw: PayloadArchive, now: datetime
) -> SourceOutcome:
    """The last 24 h of observed and predicted Port Townsend water level, 6-minute."""
    started = db.clock()
    begin = now - timedelta(hours=LEVEL_HOURS)
    try:
        async with archiving(coops, raw, ARCHIVE_PROVIDER), asyncio.timeout(FETCH_TIMEOUT_S):
            observed = await coops.water_level(PORT_TOWNSEND, LEVEL_HOURS)
            predicted = await coops.predictions(PORT_TOWNSEND, begin, LEVEL_HOURS, "6")
        levels = tides.join_levels(
            tides.parse_series(observed, "data"), tides.parse_series(predicted, "predictions")
        )
    except ERRORS as error:
        reason = describe(error)
        await db.record_failed_run(COOPS_WATER_LEVEL, reason, classify(error), status_of(error))
        return SourceOutcome(COOPS_WATER_LEVEL, "failed", error=reason)
    inserted = await store.record_levels(PORT_TOWNSEND, levels)
    await db.record_succeeded_run(COOPS_WATER_LEVEL, started, inserted)
    return SourceOutcome(COOPS_WATER_LEVEL, "ok", inserted=inserted)
