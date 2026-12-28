"""Series for the Data Explorer (TASK-0075, ADR-0028): the variable allow-list and M4 buckets.

Pure. A chart on a phone cannot take a year of 6-minute points, so each station's rows are
grouped into ``buckets`` equal-width time slices. Each slice keeps its first, last, minimum
and maximum value (M4: enough for an error-free line at one slice per pixel column), plus the
mean and the row count. A range with no more rows than buckets is returned as raw points.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

MAX_BUCKETS = 1000
MAX_STATIONS = 4
#: Observations are capped at this range; daily history may span the whole record.
MAX_OBSERVATION_DAYS = 400

#: Observation columns by name, with the unit each is stored in.
OBSERVATION_VARIABLES: dict[str, str] = {
    "temperature_c": "°C",
    "dewpoint_c": "°C",
    "humidity_pct": "%",
    "wind_speed_ms": "m/s",
    "wind_gust_ms": "m/s",
    "wind_dir_deg": "°",
    "pressure_hpa": "hPa",
    "sea_level_pressure_hpa": "hPa",
    "visibility_m": "m",
    "precip_last_hour_mm": "mm",
}

#: ``daily.<column>`` reads ``daily_history``; the station is the history source.
DAILY_VARIABLES: dict[str, str] = {
    "daily.tmax_c": "°C",
    "daily.tmin_c": "°C",
    "daily.tmean_c": "°C",
    "daily.precip_mm": "mm",
    "daily.snow_mm": "mm",
    "daily.wind_max_ms": "m/s",
}

VARIABLES: dict[str, str] = {**OBSERVATION_VARIABLES, **DAILY_VARIABLES}


def is_daily(variable: str) -> bool:
    return variable in DAILY_VARIABLES


def column(variable: str) -> str:
    """The table column behind an allowed variable; ``KeyError`` for anything else."""
    if variable not in VARIABLES:
        raise KeyError(variable)
    return variable.removeprefix("daily.")


@dataclass(frozen=True)
class Point:
    t: datetime
    v: float


@dataclass(frozen=True)
class Bucket:
    #: The start of the bucket's time slice.
    t: datetime
    min: float
    max: float
    mean: float
    first: float
    last: float
    n: int


@dataclass(frozen=True)
class Series:
    station: str
    n: int
    #: Exactly one of these is set: raw points when ``n <= buckets``, else buckets.
    points: tuple[Point, ...] | None
    buckets: tuple[Bucket, ...] | None


def check_range(variable: str, start: datetime, end: datetime, buckets: int) -> str | None:
    """Why a request is refused, or ``None`` when it is within the limits."""
    if variable not in VARIABLES:
        return f"unknown variable {variable!r}"
    if not 1 <= buckets <= MAX_BUCKETS:
        return f"buckets must be 1 to {MAX_BUCKETS}"
    if end <= start:
        return "to must be after from"
    if not is_daily(variable) and end - start > timedelta(days=MAX_OBSERVATION_DAYS):
        return f"observation ranges are at most {MAX_OBSERVATION_DAYS} days"
    return None


def index(t: datetime, start: datetime, end: datetime, buckets: int) -> int:
    """The bucket ``t`` falls in: equal slices of ``[start, end)``, the last closed at ``end``."""
    span = (end - start).total_seconds()
    i = int((t - start).total_seconds() * buckets // span)
    return min(max(i, 0), buckets - 1)


def bucket(
    rows: Iterable[tuple[datetime, float]], start: datetime, end: datetime, buckets: int
) -> tuple[Bucket, ...]:
    """M4 buckets of the rows inside ``[start, end]``, in time order; empty slices are omitted."""
    groups: dict[int, list[tuple[datetime, float]]] = {}
    for t, v in rows:
        if start <= t <= end:
            groups.setdefault(index(t, start, end, buckets), []).append((t, v))
    width = (end - start) / buckets
    out = []
    for i in sorted(groups):
        group = sorted(groups[i], key=lambda r: r[0])
        values = [v for _, v in group]
        out.append(
            Bucket(
                t=start + width * i,
                min=min(values),
                max=max(values),
                mean=round(sum(values) / len(values), 4),
                first=group[0][1],
                last=group[-1][1],
                n=len(values),
            )
        )
    return tuple(out)


def series(
    station: str,
    rows: Iterable[tuple[datetime, float | None]],
    start: datetime,
    end: datetime,
    buckets: int,
) -> Series:
    """One station's series: raw points when they fit in ``buckets``, else M4 buckets."""
    kept = sorted(
        ((t, v) for t, v in rows if v is not None and start <= t <= end), key=lambda r: r[0]
    )
    if len(kept) <= buckets:
        return Series(station, len(kept), tuple(Point(t, v) for t, v in kept), None)
    return Series(station, len(kept), None, bucket(kept, start, end, buckets))
