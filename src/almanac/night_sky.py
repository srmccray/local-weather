"""Tonight's sky (TASK-0124, ADR-0036 §2, §5, §6): the dark, clear window and the aurora watch.

Pure. The sun and moon are computed here; cloud and Kp arrive as plain values from
``ingestion`` (ADR-0014). Every time is timezone-aware UTC.

- **Night.** Astronomical dusk to dawn, the sun 18° down.
- **Dark hour.** A whole clock hour inside the night with the moon down throughout, or
  under 25 % lit.
- **Stargazing.** The longest run of dark hours under 20 % cloud, at least one hour; the
  earliest wins a tie.
- **Aurora.** A Kp period at or above 5.67 (6−, G2) that overlaps the night; at 7.67 or
  more it may be high in the sky.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from almanac.moon import phase
from almanac.moon_times import moon_up_spans
from almanac.sun import solar_events

HOUR = timedelta(hours=1)
PERIOD = timedelta(hours=3)
THIN_MOON = 0.25
CLEAR_PCT = 20.0
AURORA_KP = 5.67
HIGH_KP = 7.67

Span = tuple[datetime, datetime]


@dataclass(frozen=True)
class Night:
    dusk: datetime
    dawn: datetime


@dataclass(frozen=True)
class Window:
    start: datetime
    end: datetime
    #: ``sets``, ``rises``, ``down`` or ``thin``; ``at`` is the moonset or moonrise.
    moon: str
    moon_at: datetime | None = None


@dataclass(frozen=True)
class Aurora:
    kp_max: float
    start: datetime
    end: datetime
    high: bool


def _night_of(day: date, lat: float, lon: float) -> Night | None:
    dusk = solar_events(day, lat, lon).astronomical_dusk
    dawn = solar_events(day + timedelta(days=1), lat, lon).astronomical_dawn
    return Night(dusk, dawn) if dusk and dawn and dusk < dawn else None


def night_for(now: datetime, zone: ZoneInfo, lat: float, lon: float) -> Night | None:
    """The night in progress at ``now``, else the coming one. ``None`` without darkness."""
    today = now.astimezone(zone).date()
    last = _night_of(today - timedelta(days=1), lat, lon)
    if last is not None and now < last.dawn:
        return last
    return _night_of(today, lat, lon)


def _overlaps(a: Span, b: Span) -> bool:
    return a[0] < b[1] and b[0] < a[1]


def dark_hours(night: Night, moon_up: Sequence[Span], illumination: float) -> list[datetime]:
    """The starts of the whole hours inside ``night`` that are dark."""
    first = night.dusk.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
    if first < night.dusk:
        first += HOUR
    hours = []
    at = first
    while at + HOUR <= night.dawn:
        if illumination < THIN_MOON or not any(_overlaps((at, at + HOUR), s) for s in moon_up):
            hours.append(at)
        at += HOUR
    return hours


def _note(window: Span, night: Night, moon_up: Sequence[Span], illumination: float) -> Window:
    start, end = window
    if illumination < THIN_MOON and any(_overlaps(window, s) for s in moon_up):
        return Window(start, end, "thin")
    sets = [s[1] for s in moon_up if night.dusk < s[1] <= start]
    if sets:
        return Window(start, end, "sets", max(sets))
    rises = [s[0] for s in moon_up if end <= s[0] < night.dawn]
    if rises:
        return Window(start, end, "rises", min(rises))
    return Window(start, end, "down")


def stargazing(
    night: Night,
    dark: Sequence[datetime],
    cover: Mapping[datetime, float | None],
    moon_up: Sequence[Span],
    illumination: float,
) -> Window | None:
    """The longest run of consecutive dark hours with known cloud under 20 %."""
    runs: list[Span] = []
    for hour in sorted(dark):
        sky = cover.get(hour)
        if sky is None or sky >= CLEAR_PCT:
            continue
        if runs and runs[-1][1] == hour:
            runs[-1] = (runs[-1][0], hour + HOUR)
        else:
            runs.append((hour, hour + HOUR))
    if not runs:
        return None
    # ``max`` keeps the first of equal runs, so the earliest wins a tie.
    best = max(runs, key=lambda span: span[1] - span[0])
    return _note(best, night, moon_up, illumination)


def aurora(night: Night, periods: Sequence[tuple[datetime, float]]) -> Aurora | None:
    """The watch for periods at or above 5.67 that overlap ``night``; ``None`` otherwise."""
    active = sorted(
        (start, kp)
        for start, kp in periods
        if kp >= AURORA_KP and _overlaps((start, start + PERIOD), (night.dusk, night.dawn))
    )
    if not active:
        return None
    kp_max = max(kp for _, kp in active)
    start = max(night.dusk, active[0][0])
    end = min(night.dawn, active[-1][0] + PERIOD)
    return Aurora(kp_max, start, end, kp_max >= HIGH_KP)


def tonight(
    now: datetime,
    zone: ZoneInfo,
    lat: float,
    lon: float,
    cover: Mapping[datetime, float | None],
    periods: Sequence[tuple[datetime, float]],
) -> dict[str, Any]:
    """``almanac.json`` ``tonight``: ``aurora`` and ``stargazing``, each ``None`` when quiet."""
    night = night_for(now, zone, lat, lon)
    if night is None:
        return {"aurora": None, "stargazing": None}
    moon_up = moon_up_spans(night.dusk, night.dawn, lat, lon)
    illumination = phase(night.dusk + (night.dawn - night.dusk) / 2).illumination
    dark = [h for h in dark_hours(night, moon_up, illumination) if h + HOUR > now]
    window = stargazing(night, dark, cover, moon_up, illumination)
    watch = aurora(night, periods)
    return {
        "aurora": None
        if watch is None
        else {
            "kp_max": watch.kp_max,
            "from": watch.start.isoformat(),
            "to": watch.end.isoformat(),
            "high": watch.high,
        },
        "stargazing": None
        if window is None
        else {
            "start": window.start.isoformat(),
            "end": window.end.isoformat(),
            "moon_note": {
                "kind": window.moon,
                "at": window.moon_at.replace(microsecond=0).isoformat() if window.moon_at else None,
            },
        },
    }
