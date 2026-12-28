"""The wind rose for the Data Explorer (TASK-0078, ADR-0028). Pure.

Counts **hours**, not reports, so a 6-minute station is not weighted ten times an hourly one.
Each UTC hour's reports are averaged as a vector: the direction of the speed-weighted mean of
unit vectors, and the mean scalar speed. An hour is calm below 0.5 m/s and "variable" when it
had wind but no direction. Every other hour lands in one of 16 sectors of 22.5°, centred on
north, and one of 4 speed bins.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

SECTORS = (
    "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
)  # fmt: skip
WIDTH = 360 / len(SECTORS)
CALM_MS = 0.5
#: Lower edges of the speed bins, m/s: 0.5-4, 4-8, 8-13 and 13 and up.
BINS = (CALM_MS, 4.0, 8.0, 13.0)


@dataclass(frozen=True)
class Rose:
    hours: int
    calm: int
    variable: int
    #: ``counts[sector][bin]``, sectors in ``SECTORS`` order, bins in ``BINS`` order.
    counts: tuple[tuple[int, ...], ...]


def sector(deg: float) -> int:
    """The sector index for a direction in degrees: N covers 348.75 up to 11.25."""
    return int(((deg % 360) + WIDTH / 2) // WIDTH) % len(SECTORS)


def speed_bin(ms: float) -> int:
    """The bin for a speed of at least ``CALM_MS``."""
    return max(i for i, edge in enumerate(BINS) if ms >= edge)


def hourly(
    rows: Iterable[tuple[datetime, float | None, float | None]],
) -> list[tuple[float, float | None]]:
    """``(mean speed, mean direction or None)`` per UTC hour that had a speed report."""
    hours: dict[datetime, list[tuple[float, float | None]]] = {}
    for t, speed, direction in rows:
        if speed is None:
            continue
        key = t.replace(minute=0, second=0, microsecond=0)
        hours.setdefault(key, []).append((speed, direction))
    out = []
    for key in sorted(hours):
        reports = hours[key]
        mean = sum(s for s, _ in reports) / len(reports)
        x = sum(s * math.sin(math.radians(d)) for s, d in reports if d is not None)
        y = sum(s * math.cos(math.radians(d)) for s, d in reports if d is not None)
        has_direction = any(d is not None and s > 0 for s, d in reports)
        direction = math.degrees(math.atan2(x, y)) % 360 if has_direction else None
        out.append((mean, direction))
    return out


def rose(rows: Iterable[tuple[datetime, float | None, float | None]]) -> Rose:
    counts = [[0] * len(BINS) for _ in SECTORS]
    calm = variable = 0
    hours = hourly(rows)
    for speed, direction in hours:
        if speed < CALM_MS:
            calm += 1
        elif direction is None:
            variable += 1
        else:
            counts[sector(direction)][speed_bin(speed)] += 1
    return Rose(len(hours), calm, variable, tuple(tuple(c) for c in counts))
