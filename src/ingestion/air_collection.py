"""Air-quality sources (TASK-0015): Open-Meteo CAMS always, AirNow when a key is set."""

from __future__ import annotations

import asyncio

import httpx

from ingestion.archive import PayloadArchive, archiving
from ingestion.outcomes import SourceOutcome
from observations import aqi
from observations.air_store import AirStore
from observations.store import ObservationStore
from providers.air_quality import AirNowAdapter, OpenMeteoAirAdapter
from providers.retry import classify, describe, status_of

OPEN_METEO_AIR = aqi.OPEN_METEO
AIRNOW = aqi.AIRNOW
FETCH_TIMEOUT_S = 20.0
ERRORS = (httpx.HTTPError, TimeoutError, ValueError, KeyError, TypeError)


async def collect_open_meteo_air(
    db: ObservationStore, store: AirStore, om: OpenMeteoAirAdapter, raw: PayloadArchive
) -> SourceOutcome:
    started = db.clock()
    try:
        async with archiving(om, raw, OPEN_METEO_AIR), asyncio.timeout(FETCH_TIMEOUT_S):
            readings = aqi.parse_open_meteo(await om.hourly())
    except ERRORS as error:
        reason = describe(error)
        await db.record_failed_run(OPEN_METEO_AIR, reason, classify(error), status_of(error))
        return SourceOutcome(OPEN_METEO_AIR, "failed", error=reason)
    inserted = await store.record(OPEN_METEO_AIR, readings)
    await db.record_succeeded_run(OPEN_METEO_AIR, started, inserted)
    return SourceOutcome(OPEN_METEO_AIR, "ok", inserted=inserted)


async def collect_airnow(
    db: ObservationStore, store: AirStore, airnow: AirNowAdapter, raw: PayloadArchive
) -> SourceOutcome:
    started = db.clock()
    try:
        async with archiving(airnow, raw, AIRNOW), asyncio.timeout(FETCH_TIMEOUT_S):
            readings = aqi.parse_airnow(await airnow.current())
    except ERRORS as error:
        # httpx puts the full request URL, key included, in its error messages.
        reason = describe(error)
        await db.record_failed_run(AIRNOW, reason, classify(error), status_of(error))
        return SourceOutcome(AIRNOW, "failed", error=reason)
    inserted = await store.record(AIRNOW, readings)
    await db.record_succeeded_run(AIRNOW, started, inserted)
    return SourceOutcome(AIRNOW, "ok", inserted=inserted)
