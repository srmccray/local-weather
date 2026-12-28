"""Today against the 1991–2020 normal and the Coupeville records (TASK-0026). Pure.

Coupeville (USC00451783) observed from 1895 until it closed in 2020, so its records
are a closed period of record and are labelled with it. Its values are whole °F, so a
record is broken only by a reading above it in whole °F.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any

from almanac.history import DailyNormal, DailyRecord
from almanac.rollups import c_to_f

MIN_YEARS = 30
STATION = {"id": "USC00451783", "name": "Coupeville"}


@dataclass(frozen=True)
class Record:
    value_c: float
    year: int
    tied: bool


@dataclass(frozen=True)
class Records:
    high: Record
    low: Record
    first_year: int
    last_year: int
    years: int


def departure(observed_c: float | None, normal_c: float | None) -> float | None:
    """``observed - normal`` in °C, or ``None`` without both."""
    if observed_c is None or normal_c is None:
        return None
    return round(observed_c - normal_c, 2)


def whole_f(c: float) -> int:
    """°F rounded half up, as ACIS publishes Coupeville's values."""
    return math.floor(c_to_f(c) + 0.5)


def _record(values: Sequence[tuple[float, int]], highest: bool) -> Record:
    best = max(v for v, _ in values) if highest else min(v for v, _ in values)
    years = [y for v, y in values if whole_f(v) == whole_f(best)]
    # NWS lists the most recent year of a tie.
    return Record(best, max(years), len(years) > 1)


def records(rows: Sequence[DailyRecord]) -> Records | None:
    """The record high and low for one calendar date, or ``None`` under ``MIN_YEARS``."""
    highs = [(r.tmax_c, r.day.year) for r in rows if r.tmax_c is not None]
    lows = [(r.tmin_c, r.day.year) for r in rows if r.tmin_c is not None]
    if len({y for _, y in highs}) < MIN_YEARS or len({y for _, y in lows}) < MIN_YEARS:
        return None
    years = sorted({r.day.year for r in rows})
    return Records(
        high=_record(highs, highest=True),
        low=_record(lows, highest=False),
        first_year=years[0],
        last_year=years[-1],
        years=len(years),
    )


def beats(tmax_c: float | None, tmin_c: float | None, recs: Records | None) -> str | None:
    """``high`` or ``low`` when today breaks a record in whole °F (a high wins a tie of both)."""
    if recs is None:
        return None
    if tmax_c is not None and whole_f(tmax_c) > whole_f(recs.high.value_c):
        return "high"
    if tmin_c is not None and whole_f(tmin_c) < whole_f(recs.low.value_c):
        return "low"
    return None


def today_doc(
    day: date,
    same_day: Sequence[DailyRecord],
    normal: DailyNormal | None,
    observed: DailyRecord | None,
) -> dict[str, Any]:
    """The ``GET /api/v1/climate/today`` shape for ``day``."""
    recs = records(same_day)
    tmax = observed.tmax_c if observed else None
    tmin = observed.tmin_c if observed else None

    def rec(r: Record) -> dict[str, Any]:
        return {"value_c": r.value_c, "year": r.year, "tied": r.tied}

    return {
        "date": day,
        "station": {
            **STATION,
            "period": f"{recs.first_year}–{recs.last_year}" if recs else None,
        },
        "normal": {
            "tmax_c": normal.tmax_c if normal else None,
            "tmin_c": normal.tmin_c if normal else None,
            "precip_mm": normal.precip_mm if normal else None,
        },
        "records": (
            {"high": rec(recs.high), "low": rec(recs.low), "years": recs.years} if recs else None
        ),
        "observed": {
            "tmax_c": tmax,
            "tmin_c": tmin,
            "station": observed.station if observed else None,
            "hours": observed.hours if observed else None,
        },
        "departure_high_c": departure(tmax, normal.tmax_c if normal else None),
        "departure_low_c": departure(tmin, normal.tmin_c if normal else None),
        "new_record": beats(tmax, tmin, recs),
    }
