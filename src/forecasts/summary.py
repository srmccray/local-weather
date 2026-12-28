"""Today in a sentence (TASK-0064): at most three clauses, by priority, for the next 24 h.

Pure. Times are UTC; the web phrases them in the owner's zone and units. Tides arrive as
plain :class:`TideMark` values because ``forecasts`` may not import ``almanac`` (ADR-0014).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from forecasts.alerts import AlertRecord
from forecasts.frost import Frost
from forecasts.vintages import ForecastHour

WINDOW = timedelta(hours=24)
HOUR = timedelta(hours=1)
MAX_CLAUSES = 3
WET_POP_PCT = 40.0
WET_MM = 0.25
PEAK_MM = 2.0
GUST_MS = 11.2  # 25 mph
FREEZE_C = 0.0
SWING_C = 8.3  # 15 °F

#: Lower sorts first; equal kinds keep time order.
PRIORITY = {
    "warning": 0,
    "coastal_flood": 1,
    "rain_start": 2,
    "rain_end": 2,
    "rain_peak": 3,
    "dry": 3,
    "gust": 4,
    "frost": 5,
    "freeze": 5,
    "swing": 6,
    "king_tide": 7,
}


@dataclass(frozen=True)
class TideMark:
    time: datetime
    height_m: float
    king: bool


@dataclass(frozen=True)
class Clause:
    kind: str
    #: When it happens; ``None`` for something true now or across the window.
    at: datetime | None = None
    value: float | str | None = None
    #: When an alert ends, if known.
    until: datetime | None = None
    #: Extra facts for the wording (frost: its level, low and conditions).
    detail: dict[str, Any] | None = None


def wet(h: ForecastHour) -> bool:
    return (h.precip_probability_pct or 0) >= WET_POP_PCT or (h.precip_mm or 0) >= WET_MM


def _active(a: AlertRecord, now: datetime) -> bool:
    end = a.ends or a.expires
    return end is None or end > now


def _alert_clauses(alerts: Sequence[AlertRecord], now: datetime) -> list[Clause]:
    live = [a for a in alerts if _active(a, now)]
    out: list[Clause] = []
    warning = next((a for a in live if a.event.endswith("Warning")), None)
    if warning:
        out.append(Clause("warning", None, warning.event, warning.ends or warning.expires))
    flood = next((a for a in live if a.event.startswith("Coastal Flood")), None)
    if flood and flood is not warning:
        out.append(Clause("coastal_flood", None, flood.event, flood.ends or flood.expires))
    return out


def _rain_clauses(hours: Sequence[ForecastHour], now: datetime) -> list[Clause]:
    if not hours:
        return []
    out: list[Clause] = []
    if wet(hours[0]):
        dry = next((h for h in hours if not wet(h)), None)
        out.append(Clause("rain_end", max(dry.valid_at, now) if dry else None))
    else:
        start = next((h for h in hours if wet(h)), None)
        if start:
            out.append(Clause("rain_start", max(start.valid_at, now)))
    amounts = [(h.precip_mm, h.valid_at) for h in hours if h.precip_mm is not None]
    if out and amounts:
        mm, at = max(amounts, key=lambda a: a[0])
        if mm >= PEAK_MM:
            out.append(Clause("rain_peak", max(at, now), mm))
    return out


def _wind_and_temperature(hours: Sequence[ForecastHour], now: datetime) -> list[Clause]:
    out: list[Clause] = []
    gusts = [(h.wind_gust_ms, h.valid_at) for h in hours if h.wind_gust_ms is not None]
    if gusts:
        gust, at = max(gusts, key=lambda g: g[0])
        if gust >= GUST_MS:
            out.append(Clause("gust", max(at, now), gust))
    temps = [(h.temperature_c, h.valid_at) for h in hours if h.temperature_c is not None]
    if temps:
        lo, lo_at = min(temps, key=lambda v: v[0])
        hi = max(v for v, _ in temps)
        if lo <= FREEZE_C:
            out.append(Clause("freeze", max(lo_at, now), lo))
        if hi - lo >= SWING_C:
            out.append(Clause("swing", None, round(hi - lo, 1)))
    return out


def summarise(
    hours: Sequence[ForecastHour],
    alerts: Sequence[AlertRecord],
    tides: Sequence[TideMark],
    now: datetime,
    frost: Frost | None = None,
) -> tuple[Clause, ...]:
    """The clauses for the next 24 h, most important first, never more than three. Tonight's
    frost (TASK-0081), when it has a level, takes the place of the plain freeze clause."""
    window = [h for h in hours if h.valid_at + HOUR > now and h.valid_at < now + WINDOW]
    clauses = _alert_clauses(alerts, now) + _rain_clauses(window, now)
    weather = _wind_and_temperature(window, now)
    if frost is not None and frost.start is not None and frost.start < now + WINDOW:
        weather = [c for c in weather if c.kind != "freeze"]
        detail = {
            "level": frost.level,
            "low_c": None if frost.low_c is None else round(frost.low_c, 1),
            "clear_calm": frost.clear_calm,
            "white": frost.white,
        }
        weather.append(Clause("frost", max(frost.start, now), frost.level, detail=detail))
    if not any(c.kind.startswith("rain") for c in clauses) and not any(
        c.kind == "gust" for c in weather
    ):
        clauses.append(Clause("dry"))
    clauses += weather
    king = next(
        (t for t in sorted(tides, key=lambda t: t.time) if t.king and now <= t.time < now + WINDOW),
        None,
    )
    if king:
        clauses.append(Clause("king_tide", king.time, king.height_m))
    clauses.sort(key=lambda c: PRIORITY[c.kind])
    return tuple(clauses[:MAX_CLAUSES])


def summary_doc(clauses: Sequence[Clause], generated_from: Any) -> dict[str, Any]:
    return {
        "clauses": [
            {
                "kind": c.kind,
                "at": c.at.isoformat() if c.at else None,
                "value": c.value,
                "until": c.until.isoformat() if c.until else None,
                **({"detail": c.detail} if c.detail is not None else {}),
            }
            for c in clauses
        ],
        "generated_from": generated_from,
    }
