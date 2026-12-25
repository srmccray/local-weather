"""Tide extremes and storm surge (TASK-0014): pure parsing and rules, no I/O.

CO-OPS returns times as ``YYYY-MM-DD HH:MM`` in GMT (requested with ``time_zone=gmt``)
and heights as strings in metres relative to MLLW.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

KINDS = {"H": "high", "L": "low"}


@dataclass(frozen=True)
class TideEvent:
    time: datetime
    height_m: float
    kind: str  # "high" or "low"


@dataclass(frozen=True)
class WaterLevel:
    time: datetime
    observed_m: float
    predicted_m: float

    @property
    def surge_m(self) -> float:
        return round(self.observed_m - self.predicted_m, 3)


def parse_time(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)


def _height(value: object) -> float | None:
    try:
        return float(str(value))
    except ValueError:
        return None


def parse_extremes(payload: Mapping[str, Any]) -> list[TideEvent]:
    """High and low tides from an ``interval=hilo`` predictions response."""
    events = []
    for row in payload.get("predictions", ()):
        height, kind = _height(row.get("v")), KINDS.get(str(row.get("type", "")).upper())
        if height is not None and kind is not None:
            events.append(TideEvent(parse_time(row["t"]), height, kind))
    return alternating(events)


def parse_series(payload: Mapping[str, Any], key: str) -> dict[datetime, float]:
    """``time -> metres`` from a 6-minute ``predictions`` or ``water_level`` response."""
    series = {}
    for row in payload.get(key, ()):
        height = _height(row.get("v"))
        if height is not None:
            series[parse_time(row["t"])] = height
    return series


def _more_extreme(a: TideEvent, b: TideEvent) -> TideEvent:
    if a.kind == "high":
        return a if a.height_m >= b.height_m else b
    return a if a.height_m <= b.height_m else b


def alternating(events: Iterable[TideEvent]) -> list[TideEvent]:
    """Time-ordered extremes that strictly alternate high and low.

    A flat double tide can report two highs (or lows) in a row; the more extreme one
    stands for both, so the series always alternates.
    """
    out: list[TideEvent] = []
    for event in sorted(events, key=lambda e: e.time):
        if out and out[-1].time == event.time:
            continue
        if out and out[-1].kind == event.kind:
            out[-1] = _more_extreme(out[-1], event)
        else:
            out.append(event)
    return out


def join_levels(
    observed: Mapping[datetime, float], predicted: Mapping[datetime, float]
) -> list[WaterLevel]:
    """Pair observed and predicted points with the same timestamp, oldest first."""
    return [
        WaterLevel(time, observed[time], predicted[time])
        for time in sorted(observed.keys() & predicted.keys())
    ]


def upcoming(events: Sequence[TideEvent], now: datetime, days: int) -> list[TideEvent]:
    """The extremes in ``[now, now + days)``."""
    end = now + timedelta(days=days)
    return [e for e in events if now <= e.time < end]


SERIES = timedelta(hours=24)
#: The king-tide threshold looks this far ahead, so it never jumps on January 1.
KING_YEAR = timedelta(days=365)
KING_PERCENTILE = 0.98
KING_MIN_HIGHS = 50


def king_threshold(highs: Sequence[float]) -> float | None:
    """The nearest-rank 98th percentile of the highs, or ``None`` with too few of them."""
    if len(highs) < KING_MIN_HIGHS:
        return None
    ranked = sorted(highs)
    return ranked[math.ceil(KING_PERCENTILE * len(ranked)) - 1]


def is_king(event: TideEvent, threshold: float | None) -> bool:
    return event.kind == "high" and threshold is not None and event.height_m >= threshold


@dataclass(frozen=True)
class TideSnapshot:
    """What the dashboard shows: upcoming extremes and the recent water level."""

    station: str
    extremes: tuple[TideEvent, ...]
    level_station: str
    latest: WaterLevel | None
    series: tuple[WaterLevel, ...]
    #: The 98th percentile of the coming year's predicted highs (TASK-0021).
    king_threshold_m: float | None = None


def snapshot(
    station: str,
    events: Sequence[TideEvent],
    level_station: str,
    levels: Sequence[WaterLevel],
    now: datetime,
    days: int,
) -> TideSnapshot:
    """``events`` should reach a year ahead: the king-tide threshold uses all of them."""
    recent = tuple(w for w in levels if now - SERIES <= w.time <= now)
    year = [e.height_m for e in events if e.kind == "high" and now <= e.time < now + KING_YEAR]
    return TideSnapshot(
        station,
        tuple(upcoming(events, now, days)),
        level_station,
        recent[-1] if recent else None,
        recent,
        king_threshold(year),
    )
