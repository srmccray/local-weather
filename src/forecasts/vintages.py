"""Forecast vintages (ADR-0023): every issuance kept, SI units and UTC (ADR-0022). Pure.

An NWS gridpoint layer is a list of ``{"validTime": "<start>/<ISO-8601 duration>",
"value": v}``. Level values (temperature, wind) hold for every hour of their interval;
amounts (precipitation) are totals over it and are spread evenly so hourly sums match.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, fields
from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

HOUR = timedelta(hours=1)
DURATION = re.compile(r"^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?)?$")
#: NWS units -> factor to the SI unit we store (ADR-0022).
UNIT_FACTORS = {
    "wmoUnit:degC": 1.0,
    "wmoUnit:percent": 1.0,
    "wmoUnit:mm": 1.0,
    "wmoUnit:degree_(angle)": 1.0,
    "wmoUnit:km_h-1": 1 / 3.6,
    "wmoUnit:m_s-1": 1.0,
}
#: ForecastHour field -> (NWS gridpoint layer, is an amount over its interval).
NWS_LAYERS: dict[str, tuple[str, bool]] = {
    "temperature_c": ("temperature", False),
    "dewpoint_c": ("dewpoint", False),
    "humidity_pct": ("relativeHumidity", False),
    "wind_speed_ms": ("windSpeed", False),
    "wind_gust_ms": ("windGust", False),
    "wind_dir_deg": ("windDirection", False),
    "precip_probability_pct": ("probabilityOfPrecipitation", False),
    "precip_mm": ("quantitativePrecipitation", True),
    "sky_cover_pct": ("skyCover", False),
}


@dataclass(frozen=True)
class ForecastHour:
    valid_at: datetime
    temperature_c: float | None = None
    dewpoint_c: float | None = None
    humidity_pct: float | None = None
    wind_speed_ms: float | None = None
    wind_gust_ms: float | None = None
    wind_dir_deg: float | None = None
    precip_probability_pct: float | None = None
    precip_mm: float | None = None
    sky_cover_pct: float | None = None
    #: Open-Meteo only (TASK-0083): soil temperature at 6 cm.
    soil_temp_6cm_c: float | None = None


VALUE_FIELDS = tuple(f.name for f in fields(ForecastHour) if f.name != "valid_at")


@dataclass(frozen=True)
class Vintage:
    source: str
    model: str
    issued_at: datetime
    fetched_at: datetime
    hours: tuple[ForecastHour, ...]


@dataclass(frozen=True)
class DailySummary:
    day: date
    temperature_min_c: float | None
    temperature_max_c: float | None
    precip_mm: float | None
    precip_probability_max_pct: float | None


def parse_duration(text: str) -> timedelta:
    match = DURATION.match(text)
    if not match or text in {"P", "PT"}:
        raise ValueError(f"unsupported ISO-8601 duration {text!r}")
    days, hours, minutes = (int(part or 0) for part in match.groups())
    return timedelta(days=days, hours=hours, minutes=minutes)


def parse_interval(valid_time: str) -> tuple[datetime, int]:
    """``2026-12-25T12:00:00+00:00/PT5H`` -> (UTC start, whole hours, at least 1)."""
    start_text, slash, duration = valid_time.partition("/")
    if not slash:
        raise ValueError(f"validTime without a duration: {valid_time!r}")
    start = datetime.fromisoformat(start_text)
    if start.tzinfo is None:
        raise ValueError(f"validTime without an offset: {valid_time!r}")
    hours = int(parse_duration(duration) / HOUR)
    return start.astimezone(UTC), max(hours, 1)


def expand_layer(
    values: Iterable[Mapping[str, Any]], unit: str, amount: bool
) -> dict[datetime, float]:
    """Hourly SI values for one layer. Amounts are split evenly over their interval."""
    if unit not in UNIT_FACTORS:
        raise ValueError(f"unsupported NWS unit {unit!r}")
    factor = UNIT_FACTORS[unit]
    hourly: dict[datetime, float] = {}
    for entry in values:
        if entry.get("value") is None:
            continue
        start, hours = parse_interval(str(entry["validTime"]))
        value = float(entry["value"]) * factor
        each = value / hours if amount else value
        for offset in range(hours):
            hourly[start + offset * HOUR] = each
    return hourly


def nws_vintage(properties: Mapping[str, Any], fetched_at: datetime) -> Vintage:
    """One vintage from a raw ``/gridpoints/{office}/{x},{y}`` payload's ``properties``."""
    issued = datetime.fromisoformat(str(properties["updateTime"])).astimezone(UTC)
    layers: dict[str, dict[datetime, float]] = {}
    for name, (layer, amount) in NWS_LAYERS.items():
        data = properties.get(layer)
        # A layer NWS omits stays empty; its column is null for every hour.
        layers[name] = (
            expand_layer(data.get("values", ()), str(data.get("uom", "")), amount) if data else {}
        )
    valid = sorted({moment for series in layers.values() for moment in series})
    hours = tuple(
        ForecastHour(moment, **{name: series.get(moment) for name, series in layers.items()})
        for moment in valid
    )
    return Vintage("nws", "gridpoint", issued, fetched_at, hours)


def latest(vintages: Iterable[Vintage]) -> Vintage | None:
    """The newest issuance; a later fetch of the same issuance wins ties."""
    return max(vintages, key=lambda v: (v.issued_at, v.fetched_at), default=None)


def upcoming(vintage: Vintage, now: datetime, hours: int) -> tuple[ForecastHour, ...]:
    """Hours whose slot has not ended yet, at most ``hours`` of them."""
    start = now - HOUR
    return tuple(h for h in vintage.hours if h.valid_at > start)[:hours]


def _bound(values: Sequence[float | None], pick: Any) -> float | None:
    present = [v for v in values if v is not None]
    return pick(present) if present else None


def daily_summary(hours: Iterable[ForecastHour], zone: ZoneInfo) -> list[DailySummary]:
    """Local-day rollup: min/max temperature, total precipitation, max PoP."""
    by_day: dict[date, list[ForecastHour]] = {}
    for hour in hours:
        by_day.setdefault(hour.valid_at.astimezone(zone).date(), []).append(hour)
    summaries = []
    for day in sorted(by_day):
        group = by_day[day]
        temps = [h.temperature_c for h in group]
        precip = [h.precip_mm for h in group if h.precip_mm is not None]
        summaries.append(
            DailySummary(
                day=day,
                temperature_min_c=_bound(temps, min),
                temperature_max_c=_bound(temps, max),
                precip_mm=round(sum(precip), 3) if precip else None,
                precip_probability_max_pct=_bound([h.precip_probability_pct for h in group], max),
            )
        )
    return summaries
