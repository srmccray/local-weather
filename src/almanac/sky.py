"""One day of sky at the town point (TASK-0022): sun events, day length and the moon.

Each day also has astronomical twilight and the moon's rise and set in local time
(TASK-0123); any may be ``null``.

Computed at the town point, never the home (ADR-0021): the difference is seconds of
sunrise. The moon phase is taken at local noon, so a day has one phase name.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from almanac.moon import next_phases, phase
from almanac.moon_times import moon_events
from almanac.sun import day_length_change_s, solar_events
from core.location import TOWN_LAT, TOWN_LON


def _iso(at: datetime | None) -> str | None:
    return at.isoformat() if at is not None else None


def _span(span: tuple[datetime, datetime] | None) -> dict[str, str] | None:
    return {"start": span[0].isoformat(), "end": span[1].isoformat()} if span else None


def sky_day(day: date, zone: ZoneInfo) -> dict[str, Any]:
    """A JSON-ready document for ``day`` (a calendar date in ``zone``)."""
    sun = solar_events(day, TOWN_LAT, TOWN_LON)
    noon = datetime.combine(day, time(12), tzinfo=zone)
    moon = phase(noon)
    times = moon_events(day, TOWN_LAT, TOWN_LON, zone)
    return {
        "date": day.isoformat(),
        "sun": {
            "civil_dawn": _iso(sun.civil_dawn),
            "sunrise": _iso(sun.sunrise),
            "solar_noon": _iso(sun.solar_noon),
            "sunset": _iso(sun.sunset),
            "civil_dusk": _iso(sun.civil_dusk),
            "astronomical_dawn": _iso(sun.astronomical_dawn),
            "astronomical_dusk": _iso(sun.astronomical_dusk),
            "golden_morning": _span(sun.golden_morning),
            "golden_evening": _span(sun.golden_evening),
            "day_length_s": sun.day_length_s,
            "day_length_change_s": day_length_change_s(day, TOWN_LAT, TOWN_LON),
        },
        "moon": {
            "name": moon.name,
            "illumination": moon.illumination,
            "age_days": round(moon.age_days, 2),
            "moonrise": _iso(times.moonrise),
            "moonset": _iso(times.moonset),
        },
    }


def sky_days(start: date, count: int, zone: ZoneInfo) -> list[dict[str, Any]]:
    return [sky_day(start + timedelta(days=i), zone) for i in range(count)]


def next_moon_phases(at: datetime) -> dict[str, str]:
    return {name: when.isoformat() for name, when in next_phases(at).items()}
