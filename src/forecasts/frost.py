"""Frost risk tonight (TASK-0081, ADR-0029 §1). Pure.

From the hourly forecast at the town point, each hour of tonight (local 18:00 to 10:00) gets a
level from its 2 m temperature T:

- **killing:** T ≤ 24 °F
- **hard:** T ≤ 28 °F
- **light:** T ≤ 32 °F, or T ≤ 36 °F in an hour that is clear (sky cover ≤ 30 %) and calm
  (wind ≤ 2.2 m/s), the NWS radiational-frost band
- otherwise **none**

The night's level is the worst hour's; it starts at the first hour that reaches any frost. A
dew point at or below 0 °C at that hour means a white (visible) frost.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from forecasts.vintages import ForecastHour

LEVELS = ("none", "light", "hard", "killing")


def f_to_c(f: float) -> float:
    return (f - 32) * 5 / 9


KILLING_C = f_to_c(24)
HARD_C = f_to_c(28)
LIGHT_C = 0.0
RADIATIONAL_C = f_to_c(36)
CLEAR_PCT = 30.0
CALM_MS = 2.2
WHITE_DEWPOINT_C = 0.0
NIGHT_START = time(18)
NIGHT_END = time(10)


@dataclass(frozen=True)
class Frost:
    level: str
    #: The first frost hour, or ``None`` when the level is ``none``.
    start: datetime | None
    #: The night's lowest forecast temperature, if any hour had one.
    low_c: float | None
    #: Whether the start hour is clear and calm (radiational frost).
    clear_calm: bool
    #: Whether the start hour's dew point makes the frost visible.
    white: bool


def clear_and_calm(h: ForecastHour) -> bool:
    return (
        h.sky_cover_pct is not None
        and h.sky_cover_pct <= CLEAR_PCT
        and h.wind_speed_ms is not None
        and h.wind_speed_ms <= CALM_MS
    )


def hour_level(h: ForecastHour) -> int:
    """The level's index in ``LEVELS`` for one hour."""
    t = h.temperature_c
    if t is None:
        return 0
    if t <= KILLING_C:
        return 3
    if t <= HARD_C:
        return 2
    if t <= LIGHT_C or (t <= RADIATIONAL_C and clear_and_calm(h)):
        return 1
    return 0


def night(now: datetime, zone: ZoneInfo) -> tuple[datetime, datetime]:
    """Tonight as ``[start, end)`` in UTC: the night in progress, else the coming one."""
    local = now.astimezone(zone)
    day = local.date()
    if local.time() < NIGHT_END:
        day -= timedelta(days=1)
    start = datetime.combine(day, NIGHT_START, tzinfo=zone)
    end = datetime.combine(day + timedelta(days=1), NIGHT_END, tzinfo=zone)
    return max(start, now.astimezone(zone)).astimezone(now.tzinfo), end.astimezone(now.tzinfo)


def frost(hours: Sequence[ForecastHour], start: datetime, end: datetime) -> Frost:
    """The frost level over the hours valid in ``[start, end)``."""
    tonight = sorted((h for h in hours if start <= h.valid_at < end), key=lambda h: h.valid_at)
    temps = [h.temperature_c for h in tonight if h.temperature_c is not None]
    low = min(temps) if temps else None
    level = max((hour_level(h) for h in tonight), default=0)
    first = next((h for h in tonight if hour_level(h) > 0), None)
    if first is None:
        return Frost("none", None, low, False, False)
    white = first.dewpoint_c is not None and first.dewpoint_c <= WHITE_DEWPOINT_C
    return Frost(LEVELS[level], first.valid_at, low, clear_and_calm(first), white)


def frost_doc(f: Frost, start: datetime, end: datetime) -> dict[str, object]:
    return {
        "level": f.level,
        "start": f.start.isoformat() if f.start else None,
        "low_c": None if f.low_c is None else round(f.low_c, 1),
        "clear_calm": f.clear_calm,
        "white": f.white,
        "night_start": start.isoformat(),
        "night_end": end.isoformat(),
    }
