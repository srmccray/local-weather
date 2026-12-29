"""Forecast vintage collection (TASK-0012, TASK-0049), appended once per issuance.

NWS stamps every gridpoint with ``updateTime``; the store keys vintages on it, so a
run that sees an issuance it already has writes no forecast rows. Open-Meteo has no
run time: each model is issued at the 3-hour collection slot and skipped when its
hours match the latest stored vintage (ADR-0023).
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from datetime import UTC, datetime

import httpx

from forecasts import open_meteo
from forecasts.period_store import PeriodStore
from forecasts.periods import NarrativePeriod
from forecasts.store import ForecastStore
from forecasts.vintages import nws_vintage
from ingestion.archive import PayloadArchive, archiving
from ingestion.outcomes import SourceOutcome
from observations.store import ObservationStore
from providers.models import ForecastPeriod
from providers.nws import NwsAdapter
from providers.open_meteo import MODELS, OpenMeteoAdapter
from providers.retry import classify, describe, status_of

NWS_FORECAST = "nws-forecast"
#: Its own archive provider, so it never shares a key with the observation batch.
ARCHIVE_PROVIDER = "nws-forecast"
#: The 12-hour narrative's batches, apart from the gridpoint's so replays stay one kind.
PERIODS_ARCHIVE_PROVIDER = "nws-forecast-periods"
OPEN_METEO = "open-meteo"
FETCH_TIMEOUT_S = 20.0


async def collect_nws_forecast(
    db: ObservationStore,
    forecasts: ForecastStore,
    nws: NwsAdapter,
    archive: PayloadArchive,
    periods: PeriodStore | None = None,
) -> SourceOutcome:
    started = db.clock()
    try:
        async with archiving(nws, archive, ARCHIVE_PROVIDER), asyncio.timeout(FETCH_TIMEOUT_S):
            properties = await nws.gridpoint()
        vintage = nws_vintage(properties, datetime.now(UTC))
    except (httpx.HTTPError, TimeoutError, ValueError, KeyError) as error:
        reason = describe(error)
        await db.record_failed_run(NWS_FORECAST, reason, classify(error), status_of(error))
        return SourceOutcome(NWS_FORECAST, "failed", error=reason)
    inserted = len(vintage.hours) if await forecasts.append(vintage) else 0
    # The 12-hour narrative (TASK-0019) is a second request. Its failure keeps the
    # vintage and the last good narrative, and makes the run partial.
    problem: str | None = None
    if periods is not None:
        try:
            async with (
                archiving(nws, archive, PERIODS_ARCHIVE_PROVIDER),
                asyncio.timeout(FETCH_TIMEOUT_S),
            ):
                fetched = await nws.daily_forecast()
            await periods.replace(narrative(fetched))
        except (httpx.HTTPError, TimeoutError, ValueError, KeyError) as failure:
            problem = f"forecast periods: {type(failure).__name__}: {failure}"
    await db.record_succeeded_run(NWS_FORECAST, started, inserted)
    status = "partial" if problem else "ok"
    return SourceOutcome(NWS_FORECAST, status, inserted=inserted, error=problem)


def narrative(periods: Sequence[ForecastPeriod]) -> list[NarrativePeriod]:
    """Provider periods as the forecasts context's own type, numbered in order from 1."""
    return [
        NarrativePeriod(
            number=i,
            name=p.name,
            start=p.start,
            end=p.end,
            is_daytime=p.is_daytime,
            temperature_c=p.temperature_c,
            precip_probability_pct=p.precip_probability_pct,
            wind_speed_ms=p.wind_speed_ms,
            wind_dir_deg=p.wind_dir_deg,
            short_forecast=p.short_forecast,
            detailed_forecast=p.detailed_forecast,
            issued_at=p.issued_at,
        )
        for i, p in enumerate(sorted(periods, key=lambda p: p.start), start=1)
    ]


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
        reason = describe(error)
        await db.record_failed_run(OPEN_METEO, reason, classify(error), status_of(error))
        return SourceOutcome(OPEN_METEO, "failed", error=reason)
    inserted = 0
    for vintage in vintages:
        if await forecasts.append(vintage, skip_unchanged=True):
            inserted += len(vintage.hours)
    await db.record_succeeded_run(OPEN_METEO, started, inserted)
    return SourceOutcome(OPEN_METEO, "ok", inserted=inserted)
