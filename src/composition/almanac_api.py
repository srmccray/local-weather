"""Owner-only almanac route (TASK-0022): computed, so it never touches the database."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, time
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import APIRouter

from almanac.sky import next_moon_phases, sky_day


def build_almanac_router(clock: Callable[[], datetime], zone: ZoneInfo) -> APIRouter:
    router = APIRouter(tags=["almanac"])

    @router.get("/almanac")
    async def almanac(date: date | None = None) -> dict[str, Any]:
        """Sun events, day length and its change, and the moon for ``date`` (default:
        today in ``HOME_TZ``), with the next principal moon phases after that day's noon."""
        now = clock()
        day = date or now.astimezone(zone).date()
        doc = sky_day(day, zone)
        anchor = now if date is None else datetime.combine(day, time(12), tzinfo=zone)
        doc["next_phases"] = next_moon_phases(anchor)
        return doc

    return router
