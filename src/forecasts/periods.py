"""NWS 12-hour narrative periods (TASK-0019): pure pairing with the local days and icons.

``forecast_periods`` holds only the latest issuance: it is replaced on each fetch,
because only the latest narrative is shown. Pairing puts a period on the local date
its start falls on, as ``day`` or ``night``. Each slot keeps the lowest-numbered
period, so no period lands on two days and no day has two of either.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

from forecasts.vintages import DailySummary

ICONS = (
    "clear",
    "partly",
    "cloudy",
    "drizzle",
    "rain",
    "heavy-rain",
    "showers",
    "sleet",
    "snow",
    "fog",
    "wind",
    "thunder",
)

#: First match wins, so precipitation outranks sky cover and wind. The web's
#: ``lib/conditions.ts`` mirrors these rules; ``tests/fixtures/icon_cases.json`` checks both.
RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("thunder", ("thunder", "t-storm", "tstorm")),
    ("sleet", ("sleet", "freezing", "ice pellets", "wintry mix")),
    ("snow", ("snow", "flurr", "wintry", "blizzard")),
    ("heavy-rain", ("heavy rain",)),
    ("showers", ("shower",)),
    ("rain", ("rain",)),
    ("drizzle", ("drizzle",)),
    ("fog", ("fog", "haze", "smoke", "mist")),
    ("wind", ("wind", "breezy", "blustery", "gust")),
    ("partly", ("partly", "mostly sunny", "mostly clear", "becoming sunny")),
    ("cloudy", ("cloudy", "overcast", "cloud")),
    ("clear", ("sunny", "clear", "fair")),
)
DEFAULT_ICON = "cloudy"


@dataclass(frozen=True)
class NarrativePeriod:
    number: int
    name: str
    start: datetime
    end: datetime
    is_daytime: bool
    temperature_c: float | None
    precip_probability_pct: float | None
    wind_speed_ms: float | None
    wind_dir_deg: float | None
    short_forecast: str
    detailed_forecast: str
    issued_at: datetime | None


def icon(short_forecast: str) -> str:
    """One of :data:`ICONS` for any wording (night variants are drawn by the client)."""
    text = short_forecast.lower()
    for key, words in RULES:
        if any(word in text for word in words):
            return key
    return DEFAULT_ICON


def period_doc(p: NarrativePeriod) -> dict[str, Any]:
    return {
        "number": p.number,
        "name": p.name,
        "start": p.start.isoformat(),
        "end": p.end.isoformat(),
        "is_daytime": p.is_daytime,
        "temperature_c": p.temperature_c,
        "pop": p.precip_probability_pct,
        "short": p.short_forecast,
        "detailed": p.detailed_forecast,
        "icon": icon(p.short_forecast),
    }


def pair(
    periods: Sequence[NarrativePeriod], zone: ZoneInfo
) -> dict[tuple[date, str], NarrativePeriod]:
    """(local date, ``day`` or ``night``) -> the lowest-numbered period for that slot."""
    slots: dict[tuple[date, str], NarrativePeriod] = {}
    for p in sorted(periods, key=lambda p: p.number):
        slots.setdefault((p.start.astimezone(zone).date(), "day" if p.is_daytime else "night"), p)
    return slots


def outlook(
    days: Sequence[DailySummary], periods: Sequence[NarrativePeriod], zone: ZoneInfo
) -> list[dict[str, Any]]:
    """Each ``daily.json`` day with ``day_period`` and ``night_period``, or ``None``.

    Not ``day`` and ``night``: ``day`` is already the summary's local date.
    """
    slots = pair(periods, zone)
    out = []
    for d in days:
        doc: dict[str, Any] = {**vars(d)}
        for kind in ("day", "night"):
            p = slots.get((d.day, kind))
            doc[f"{kind}_period"] = (
                {
                    "name": p.name,
                    "short": p.short_forecast,
                    "detailed": p.detailed_forecast,
                    "icon": icon(p.short_forecast),
                    "pop": p.precip_probability_pct,
                }
                if p
                else None
            )
        out.append(doc)
    return out
