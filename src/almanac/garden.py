"""The growing season so far (TASK-0082, ADR-0029 §2 and §3). Pure.

- **Growing degree days**, base 50 °F, modified method: the daily maximum is capped at 86 °F and
  both values are floored at 50 °F, then ``(max + min) / 2 - 50`` in °F-days. Summed from
  January 1 over the merged daily history, and over the 1991–2020 normals for the same days.
- **Chill hours**, the 0–45 °F model: hours at or below 45 °F since the latest November 1
  (local). Hours past ERA5's lag come from a station's hourly means and are counted as
  estimated.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

BASE_F = 50.0
CAP_F = 86.0
CHILL_F = 45.0


def c_to_f(c: float) -> float:
    return c * 9 / 5 + 32


def gdd(tmax_c: float, tmin_c: float) -> float:
    """One day's growing degree days (°F-days), modified method."""
    hi = min(max(c_to_f(tmax_c), BASE_F), CAP_F)
    lo = min(max(c_to_f(tmin_c), BASE_F), CAP_F)
    return (hi + lo) / 2 - BASE_F


@dataclass(frozen=True)
class Season:
    since: date
    total_f: float
    #: The normal over the same days, or ``None`` when any of them lacks a normal.
    normal_f: float | None
    days: int
    #: Days since ``since`` with no high or low; they add nothing.
    missing: int


def _get(day: Mapping[str, Any], key: str) -> float | None:
    value = day.get(key)
    return None if value is None else float(value)


def season_gdd(days: Iterable[Mapping[str, Any]], today: date) -> Season:
    """Degree days since January 1 from ``history.json`` day docs (``date``, ``tmax_c``,
    ``tmin_c``, ``normal_tmax_c``, ``normal_tmin_c``)."""
    since = date(today.year, 1, 1)
    total = normal = 0.0
    counted = missing = 0
    normal_ok = True
    for d in days:
        day = d["date"]
        if not since <= day <= today:
            continue
        counted += 1
        hi, lo = _get(d, "tmax_c"), _get(d, "tmin_c")
        if hi is None or lo is None:
            missing += 1
        else:
            total += gdd(hi, lo)
        n_hi, n_lo = _get(d, "normal_tmax_c"), _get(d, "normal_tmin_c")
        if n_hi is None or n_lo is None:
            normal_ok = False
        else:
            normal += gdd(n_hi, n_lo)
    return Season(since, total, normal if normal_ok and counted else None, counted, missing)


def season_start(today: date) -> date:
    """The latest November 1 on or before ``today``."""
    year = today.year if today.month >= 11 else today.year - 1
    return date(year, 11, 1)


def hourly_means(rows: Iterable[tuple[datetime, float | None]]) -> list[tuple[datetime, float]]:
    """The mean of each UTC hour's readings, oldest first."""
    hours: dict[datetime, list[float]] = {}
    for t, v in rows:
        if v is not None:
            hours.setdefault(t.replace(minute=0, second=0, microsecond=0), []).append(v)
    return [(h, sum(vs) / len(vs)) for h, vs in sorted(hours.items())]


@dataclass(frozen=True)
class Chill:
    since: date
    hours: int
    #: Of ``hours``, those from station readings rather than ERA5.
    estimated: int
    #: The newest hour counted, if any.
    through: datetime | None


def chill_hours(
    modelled: Sequence[tuple[datetime, float]],
    observed: Sequence[tuple[datetime, float]],
    today: date,
    zone: ZoneInfo,
    now: datetime,
) -> Chill:
    """Hours at or below 45 °F since the latest local November 1. ``observed`` hours count only
    after the newest ``modelled`` hour, and only up to ``now``."""
    since = season_start(today)
    start = datetime.combine(since, time(), tzinfo=zone)
    era5 = [(t, v) for t, v in modelled if start <= t <= now]
    last = max((t for t, _ in era5), default=None)
    station = [(t, v) for t, v in observed if start <= t <= now and (last is None or t > last)]
    cold = sum(1 for _, v in era5 if c_to_f(v) <= CHILL_F)
    estimated = sum(1 for _, v in station if c_to_f(v) <= CHILL_F)
    through = max((t for t, _ in [*era5, *station]), default=None)
    return Chill(since, cold + estimated, estimated, through)


#: A local day's soil mean needs at least this many forecast hours.
SOIL_MIN_HOURS = 12
SOIL_DAYS = 7


def soil_doc(
    hours: Sequence[tuple[datetime, float | None]], now: datetime, zone: ZoneInfo
) -> dict[str, Any]:
    """6 cm soil temperature (TASK-0083): the hour nearest ``now`` (within an hour) and the mean
    of each of the next 7 local days, today first, from the forecast's hours."""
    known = [(t, v) for t, v in hours if v is not None]
    near = min(known, key=lambda h: abs(h[0] - now), default=None)
    current = near[1] if near and abs(near[0] - now) <= timedelta(hours=1) else None
    today = now.astimezone(zone).date()
    by_day: dict[date, list[float]] = {}
    for t, v in known:
        by_day.setdefault(t.astimezone(zone).date(), []).append(v)
    days = []
    for k in range(SOIL_DAYS):
        day = today + timedelta(days=k)
        values = by_day.get(day, [])
        mean = round(sum(values) / len(values), 1) if len(values) >= SOIL_MIN_HOURS else None
        days.append({"date": day.isoformat(), "mean_c": mean})
    return {"depth_cm": 6, "now_c": current, "days": days}


def garden_doc(season: Season, chill: Chill, soil: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "soil": soil,
        "gdd": {
            "base_f": BASE_F,
            "cap_f": CAP_F,
            "since": season.since.isoformat(),
            "total_f": round(season.total_f, 1),
            "normal_f": None if season.normal_f is None else round(season.normal_f, 1),
            "days": season.days,
            "missing": season.missing,
        },
        "chill": {
            "threshold_f": CHILL_F,
            "since": chill.since.isoformat(),
            "hours": chill.hours,
            "estimated": chill.estimated,
            "through": chill.through.isoformat() if chill.through else None,
        },
    }
