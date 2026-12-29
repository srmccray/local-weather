"""Marine sources (TASK-0024): NWS zone text for PZZ133/PZZ134 and Open-Meteo Marine waves."""

from __future__ import annotations

import asyncio

import httpx

from forecasts import marine
from forecasts.marine_store import MarineStore
from ingestion.archive import PayloadArchive, archiving
from ingestion.outcomes import SourceOutcome
from observations.store import ObservationStore
from providers.marine import OpenMeteoMarineAdapter
from providers.nws import NwsAdapter
from providers.retry import classify, describe, status_of

NWS_MARINE = "nws-marine"
OPEN_METEO_MARINE = "open-meteo-marine"
FETCH_TIMEOUT_S = 20.0
ERRORS = (httpx.HTTPError, TimeoutError, ValueError, KeyError, TypeError)


async def _zone(nws: NwsAdapter, zone: str) -> list[marine.MarinePeriod] | BaseException:
    try:
        async with asyncio.timeout(FETCH_TIMEOUT_S):
            return marine.parse_zone(zone, await nws.marine_forecast(zone))
    except ERRORS as error:
        return error


async def collect_marine_text(
    db: ObservationStore, store: MarineStore, nws: NwsAdapter, raw: PayloadArchive
) -> SourceOutcome:
    """Both zones; one failing keeps the other and reports ``partial``."""
    started = db.clock()
    async with archiving(nws, raw, NWS_MARINE):
        results = await asyncio.gather(*(_zone(nws, z) for z in marine.ZONES))
    failed = tuple(
        z for z, r in zip(marine.ZONES, results, strict=True) if isinstance(r, BaseException)
    )
    errors = [r for r in results if isinstance(r, BaseException)]
    reasons = "; ".join(
        f"{z}: {describe(r)}"
        for z, r in zip(marine.ZONES, results, strict=True)
        if isinstance(r, BaseException)
    )
    if len(failed) == len(marine.ZONES):
        first = errors[0]
        await db.record_failed_run(NWS_MARINE, reasons, classify(first), status_of(first))
        return SourceOutcome(NWS_MARINE, "failed", failed_stations=failed, error=reasons)
    written = 0
    for zone, result in zip(marine.ZONES, results, strict=True):
        if not isinstance(result, BaseException):
            written += await store.replace_zone(zone, result)
    await db.record_succeeded_run(NWS_MARINE, started, written)
    status = "partial" if failed else "ok"
    return SourceOutcome(NWS_MARINE, status, written, 0, failed, reasons or None)


async def collect_open_meteo_marine(
    db: ObservationStore, store: MarineStore, om: OpenMeteoMarineAdapter, raw: PayloadArchive
) -> SourceOutcome:
    started = db.clock()
    try:
        async with archiving(om, raw, OPEN_METEO_MARINE), asyncio.timeout(FETCH_TIMEOUT_S):
            hours = marine.parse_open_meteo(await om.hourly())
    except ERRORS as error:
        reason = describe(error)
        await db.record_failed_run(OPEN_METEO_MARINE, reason, classify(error), status_of(error))
        return SourceOutcome(OPEN_METEO_MARINE, "failed", error=reason)
    inserted = await store.record_hours(hours)
    await db.record_succeeded_run(OPEN_METEO_MARINE, started, inserted)
    return SourceOutcome(OPEN_METEO_MARINE, "ok", inserted, len(hours) - inserted)
