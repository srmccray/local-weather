"""The SWPC Kp source (TASK-0122): fetch, parse and upsert the 3-day forecast."""

from __future__ import annotations

import asyncio
from datetime import datetime

import httpx

from almanac.kp_store import Kp, KpStore
from ingestion.archive import PayloadArchive, archiving
from ingestion.outcomes import SourceOutcome
from observations.store import ObservationStore
from providers.retry import classify, describe, status_of
from providers.swpc import SwpcAdapter
from providers.swpc_normalize import parse_kp_forecast

SWPC_KP = "swpc-kp"
FETCH_TIMEOUT_S = 20.0
ERRORS = (httpx.HTTPError, TimeoutError, ValueError, KeyError, TypeError)


async def collect_kp(
    db: ObservationStore, store: KpStore, swpc: SwpcAdapter, raw: PayloadArchive, now: datetime
) -> SourceOutcome:
    """A body with no usable period fails the run, so a broken feed is alarmed on."""
    started = db.clock()
    try:
        async with archiving(swpc, raw, SWPC_KP), asyncio.timeout(FETCH_TIMEOUT_S):
            periods = parse_kp_forecast(await swpc.kp_forecast())
        if not periods:
            raise ValueError("SWPC Kp: no usable period")
    except ERRORS as error:
        reason = describe(error)
        await db.record_failed_run(SWPC_KP, reason, classify(error), status_of(error))
        return SourceOutcome(SWPC_KP, "failed", error=reason)
    rows = [Kp(p.start, p.kp, p.kind, p.scale) for p in periods]
    inserted = await store.record(rows, now)
    await db.record_succeeded_run(SWPC_KP, started, inserted)
    return SourceOutcome(SWPC_KP, "ok", inserted, len(rows) - inserted)
