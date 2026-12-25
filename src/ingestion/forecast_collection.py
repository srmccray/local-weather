"""Forecast vintage collection (TASK-0012): one raw gridpoint per run, appended once per issuance.

NWS stamps every gridpoint with ``updateTime``. The store keys vintages on it, so a
run that sees an issuance it already has writes no forecast rows (ADR-0023).
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import httpx

from forecasts.store import ForecastStore
from forecasts.vintages import nws_vintage
from ingestion.archive import PayloadArchive, archiving
from ingestion.outcomes import SourceOutcome
from observations.store import ObservationStore
from providers.nws import NwsAdapter

NWS_FORECAST = "nws-forecast"
#: Its own archive provider, so it never shares a key with the observation batch.
ARCHIVE_PROVIDER = "nws-forecast"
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
