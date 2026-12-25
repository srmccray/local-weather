"""Read today's climate comparison from the history store (TASK-0026)."""

from __future__ import annotations

from datetime import date
from typing import Any

from almanac.climate import STATION, today_doc
from almanac.history_days import COUPEVILLE, NWS_OBSERVED
from almanac.history_store import HistoryStore


async def climate_today(store: HistoryStore, day: date) -> dict[str, Any]:
    """Normal, Coupeville records and our own rollup for ``day``."""
    same_day = await store.same_day(COUPEVILLE, day.month, day.day)
    normal = await store.normal(STATION["id"], day.month, day.day)
    observed = next((r for r in await store.day(day) if r.source == NWS_OBSERVED), None)
    return today_doc(day, same_day, normal, observed)
