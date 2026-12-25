"""Today's summary for the hero (TASK-0017): pure, rendered into ``now.json``.

"Today" is the primary station since local midnight in ``HOME_TZ``; midnight is built
in that zone, so the window is right on DST days (23 or 25 hours long).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from observations.aggregate import StoredObservation

STATION_NAMES = {
    "K0S9": "Port Townsend",
    "KNUW": "Whidbey NAS",
    "KPAE": "Paine Field",
    "C1035": "CWOP C1035",
}
TENDENCY_SPAN = timedelta(hours=3)
TENDENCY_SLACK = timedelta(minutes=30)
STEADY_HPA = 1.0


@dataclass(frozen=True)
class TodaySummary:
    high_c: float | None
    low_c: float | None
    precip_mm: float | None
    pressure_tendency_hpa: float | None
    pressure_trend: str | None  # "rising", "falling" or "steady"


def local_midnight(now: datetime, zone: ZoneInfo) -> datetime:
    return datetime.combine(now.astimezone(zone).date(), time(0), tzinfo=zone)


def trend(tendency: float | None) -> str | None:
    if tendency is None:
        return None
    if abs(tendency) <= STEADY_HPA:
        return "steady"
    return "rising" if tendency > 0 else "falling"


def tendency(rows: Sequence[StoredObservation]) -> float | None:
    """Sea-level pressure now minus the reading nearest 3 h earlier (within ±30 min)."""
    readings = sorted(
        (r.record.key.observed_at, r.record.values.sea_level_pressure_hpa)
        for r in rows
        if r.record.values.sea_level_pressure_hpa is not None
    )
    if not readings:
        return None
    latest_at, latest = readings[-1]
    target = latest_at - TENDENCY_SPAN
    candidates = [
        (abs(at - target), value) for at, value in readings if abs(at - target) <= TENDENCY_SLACK
    ]
    if not candidates:
        return None
    earlier = min(candidates, key=lambda c: c[0])[1]
    assert latest is not None and earlier is not None
    return round(latest - earlier, 1)


def today(rows: Sequence[StoredObservation], now: datetime, zone: ZoneInfo) -> TodaySummary:
    start = local_midnight(now, zone)
    since = [r for r in rows if start <= r.record.key.observed_at <= now]
    temps = [
        r.record.values.temperature_c for r in since if r.record.values.temperature_c is not None
    ]
    precip = [
        r.record.values.precip_last_hour_mm
        for r in since
        if r.record.values.precip_last_hour_mm is not None
    ]
    change = tendency([r for r in rows if r.record.key.observed_at <= now])
    return TodaySummary(
        high_c=max(temps) if temps else None,
        low_c=min(temps) if temps else None,
        precip_mm=round(sum(precip), 2) if precip else None,
        pressure_tendency_hpa=change,
        pressure_trend=trend(change),
    )
