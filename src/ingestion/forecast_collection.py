"""Forecast vintage collection (TASK-0012, TASK-0049), appended once per issuance.

NWS stamps every gridpoint with ``updateTime``; the store keys vintages on it, so a
run that sees an issuance it already has writes no forecast rows. Open-Meteo has no
run time: each model is issued at the 3-hour collection slot and skipped when its
hours match the latest stored vintage (ADR-0023).
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import httpx

from forecasts import open_meteo
from forecasts.store import ForecastStore
from forecasts.vintages import nws_vintage
from ingestion.archive import PayloadArchive, archiving
from ingestion.outcomes import SourceOutcome
from observations.store import ObservationStore
from providers.nws import NwsAdapter
from providers.open_meteo import MODELS, OpenMeteoAdapter

NWS_FORECAST = "nws-forecast"
#: Its own archive provider, so it never shares a key with the observation batch.
ARCHIVE_PROVIDER = "nws-forecast"
OPEN_METEO = "open-meteo"
FETCH_TIMEOUT_S = 20.0


async def collect_nws_forecast(
    db: ObservationStore, forecasts: ForecastStore, nws: NwsAdapter, archive: PayloadArchive
) -> SourceOutcome:
    started = db.clock()
    try:
        async with archiving(nws, archive, ARCHIVE_PROVIDER), asyncio.timeout(FETCH_TIMEOUT_S):
            properties = await nws.gridpoint()
        vintage = nws_vintage(properties, datetime.now(UTC))
    except (httpx.HTTPError, TimeoutError, ValueError, KeyError) as error:
        reason = f"{type(error).__name__}: {error}"
        await db.record_failed_run(NWS_FORECAST, reason)
        return SourceOutcome(NWS_FORECAST, "failed", error=reason)
    inserted = len(vintage.hours) if await forecasts.append(vintage) else 0
    await db.record_succeeded_run(NWS_FORECAST, started, inserted)
    return SourceOutcome(NWS_FORECAST, "ok", inserted=inserted)


async def collect_open_meteo(
    db: ObservationStore,
    forecasts: ForecastStore,
    om: OpenMeteoAdapter,
    archive: PayloadArchive,
    now: datetime,
) -> SourceOutcome:
    started = db.clock()
    try:
        async with archiving(om, archive, OPEN_METEO), asyncio.timeout(FETCH_TIMEOUT_S):
            payload = await om.forecast()
        vintages = open_meteo.split_models(
            payload, MODELS, open_meteo.collection_slot(now), datetime.now(UTC)
        )
    except (httpx.HTTPError, TimeoutError, ValueError, KeyError, TypeError) as error:
        reason = f"{type(error).__name__}: {error}"
        await db.record_failed_run(OPEN_METEO, reason)
        return SourceOutcome(OPEN_METEO, "failed", error=reason)
    inserted = 0
    for vintage in vintages:
        if await forecasts.append(vintage, skip_unchanged=True):
            inserted += len(vintage.hours)
    await db.record_succeeded_run(OPEN_METEO, started, inserted)
    return SourceOutcome(OPEN_METEO, "ok", inserted=inserted)
