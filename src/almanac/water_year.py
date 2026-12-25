"""Rain since October 1, the Pacific Northwest water year, against normal (TASK-0027). Pure.

A water year is named for the year it ends in, as USGS numbers them: water year 2027
runs from 2026-10-01 to 2027-09-30. Context years come from Coupeville's observed
record; a year counts when at least 95% of its days in the window have a value.
"""

from __future__ import annotations

from calendar import isleap
from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import date, timedelta
from typing import Any

from almanac.history import DailyNormal

COMPLETE = 0.95


def water_year_start(day: date) -> date:
    return date(day.year if day.month >= 10 else day.year - 1, 10, 1)


def water_year(day: date) -> int:
    return water_year_start(day).year + 1


def window_days(wy: int, month: int, day: int) -> int:
    """Calendar days from October 1 to ``month``/``day`` inside water year ``wy``."""
    start = date(wy - 1, 10, 1)
    year = wy - 1 if month >= 10 else wy
    if (month, day) == (2, 29) and not isleap(year):
        day = 28
    return (date(year, month, day) - start).days + 1


def accumulate(daily: Sequence[float | None]) -> tuple[list[float], int]:
    """Running totals; a missing day adds nothing and is counted."""
    total, out, missing = 0.0, [], 0
    for value in daily:
        if value is None:
            missing += 1
        else:
            total += value
        out.append(round(total, 2))
    return out, missing


def normal_series(
    normals: Mapping[tuple[int, int], DailyNormal], start: date, end: date
) -> list[float]:
    """The cumulative normal for each day from ``start`` to ``end`` (Feb 29 only in leap years)."""
    out, total, day = [], 0.0, start
    while day <= end:
        n = normals.get((day.month, day.day))
        total += n.precip_mm if n and n.precip_mm is not None else 0.0
        out.append(round(total, 2))
        day += timedelta(days=1)
    return out


def percent_of_normal(observed: float, normal: float) -> int | None:
    if normal <= 0:
        return None
    return round(100 * observed / normal)


def complete_years(
    totals: Mapping[int, tuple[float, int]], month: int, day: int, before: int
) -> dict[int, float]:
    """Water years before ``before`` with at least 95% of the window present: wy -> total."""
    return {
        wy: total
        for wy, (total, present) in totals.items()
        if wy < before and present >= COMPLETE * window_days(wy, month, day)
    }


def context(
    full: Mapping[int, tuple[float, int]],
    window: Mapping[int, tuple[float, int]],
    day: date,
    total_mm: float,
) -> dict[str, Any] | None:
    """Wettest and driest complete water years, and this year's to-date rank among them."""
    wy = water_year(day)
    years = complete_years(full, 9, 30, wy)
    to_date = complete_years(window, day.month, day.day, wy)
    if not years or not to_date:
        return None
    wettest = max(years, key=lambda y: (years[y], y))
    driest = min(years, key=lambda y: (years[y], -y))
    return {
        "wettest": {"water_year": wettest, "total_mm": round(years[wettest], 1)},
        "driest": {"water_year": driest, "total_mm": round(years[driest], 1)},
        "rank": 1 + sum(1 for t in to_date.values() if t > total_mm),
        "of": len(to_date) + 1,
        "first_year": min(years),
        "last_year": max(years),
    }


def water_year_doc(
    day: date,
    days: Sequence[Mapping[str, Any]],
    normals: Mapping[tuple[int, int], DailyNormal],
    full: Mapping[int, tuple[float, int]],
    window: Mapping[int, tuple[float, int]],
) -> dict[str, Any]:
    """The ``GET /api/v1/climate/water-year`` shape. ``days`` are history day docs."""
    start = water_year_start(day)
    by_date = {d["date"]: d for d in days}
    dates = [start + timedelta(days=i) for i in range((day - start).days + 1)]
    rows = [by_date.get(d) for d in dates]
    rain = [r["precip_mm"] if r else None for r in rows]
    sources = [
        r["sources"]["precip"]["source"] if r and r["sources"]["precip"] else None for r in rows
    ]
    cumulative, missing = accumulate(rain)
    normal = normal_series(normals, start, day)
    total = cumulative[-1]
    return {
        "water_year": water_year(day),
        "start": start,
        "through": day,
        "series": [
            {"date": d, "cumulative_mm": c, "normal_mm": n, "source": s}
            for d, c, n, s in zip(dates, cumulative, normal, sources, strict=True)
        ],
        "total_mm": total,
        "normal_to_date_mm": normal[-1],
        "percent_of_normal": percent_of_normal(total, normal[-1]),
        "missing_days": missing,
        "sources": dict(Counter(s for s in sources if s)),
        "context": context(full, window, day, total),
    }
