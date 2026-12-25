"""Read today's climate comparison from the history store (TASK-0026)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date
from typing import Any

from almanac.climate import STATION, today_doc
from almanac.history_days import COUPEVILLE, NWS_OBSERVED, days_doc
from almanac.history_store import HistoryStore
from almanac.water_year import water_year_doc, water_year_start


async def climate_today(store: HistoryStore, day: date) -> dict[str, Any]:
    """Normal, Coupeville records and our own rollup for ``day``."""
    same_day = await store.same_day(COUPEVILLE, day.month, day.day)
    normal = await store.normal(STATION["id"], day.month, day.day)
    observed = next((r for r in await store.day(day) if r.source == NWS_OBSERVED), None)
    return today_doc(day, same_day, normal, observed)


async def water_year_today(
    store: HistoryStore, day: date, days: Sequence[Mapping[str, Any]] | None = None
) -> dict[str, Any]:
    """Rain since October 1 by the history source rule, against the Coupeville normal and
    its complete water years. ``days`` may pass history day docs already read."""
    normals = await store.normals(STATION["id"])
    if days is None:
        start = water_year_start(day)
        days = days_doc(start, day, await store.between(start, day), normals)
    full = await store.water_year_totals(COUPEVILLE)
    window = await store.water_year_totals(COUPEVILLE, (day.month, day.day))
    return water_year_doc(day, days, normals, full, window)
