"""The fail-closed location redactor for raw views and exports (TASK-0079, ADR-0021, ADR-0028).

``redact(value, home)`` walks any JSON-like value and:

1. drops the keys ``latitude``, ``longitude``, ``lat``, ``lon``, ``elevation`` and ``geometry``
   (any case) at every depth;
2. rewrites coordinate-bearing URLs (``/points/{lat},{lon}``, ``latitude=``/``longitude=``,
   ``lat=``/``lon=``, ``elevation=``) to the town-level point;
3. then fails closed: any number left, or any decimal written inside a string, within
   ``TOLERANCE`` of the home latitude or longitude (either sign) raises ``LocationLeak``.

The exception carries the field path only, never the value. Keys named in ``measured`` hold
stored measurements (a humidity of 48.09 % is not a latitude), so their numbers skip step 3;
their strings are still checked.
"""

from __future__ import annotations

import re
from collections.abc import Collection
from dataclasses import dataclass
from typing import Any

from core.location import TOWN_ELEVATION_M, TOWN_POINT, HomeLocation, PublicLocation

DROPPED = frozenset({"latitude", "longitude", "lat", "lon", "elevation", "geometry"})
TOLERANCE = 0.0005

_POINTS = re.compile(r"(/points/)-?\d+(?:\.\d+)?(?:,|%2C)-?\d+(?:\.\d+)?", re.IGNORECASE)
_LAT = re.compile(r"([?&;](?:lat|latitude)=)[^&#;\s\"']*", re.IGNORECASE)
_LON = re.compile(r"([?&;](?:lon|longitude)=)[^&#;\s\"']*", re.IGNORECASE)
_ELEVATION = re.compile(r"([?&;]elevation=)[^&#;\s\"']*", re.IGNORECASE)
_DECIMAL = re.compile(r"\d+\.\d+")


class LocationLeak(Exception):
    """A value still held the home position after redaction. ``path`` names the field."""

    def __init__(self, path: str) -> None:
        super().__init__(f"home position at {path or '<root>'}")
        self.path = path


def rewrite_url(text: str, town: PublicLocation = TOWN_POINT) -> str:
    """``text`` with points-path, lat, lon and elevation values set to the town point."""
    text = _POINTS.sub(lambda m: f"{m.group(1)}{town.latitude},{town.longitude}", text)
    text = _LAT.sub(lambda m: f"{m.group(1)}{town.latitude}", text)
    text = _LON.sub(lambda m: f"{m.group(1)}{town.longitude}", text)
    return _ELEVATION.sub(lambda m: f"{m.group(1)}{TOWN_ELEVATION_M:g}", text)


def near_home(number: float, home: HomeLocation) -> bool:
    size = abs(number)
    return any(abs(size - abs(c)) <= TOLERANCE for c in (home.latitude, home.longitude))


def _check_text(text: str, home: HomeLocation, path: str) -> None:
    if any(near_home(float(m.group()), home) for m in _DECIMAL.finditer(text)):
        raise LocationLeak(path)


def _walk(value: Any, ctx: _Context, path: str, exempt: bool) -> Any:
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            name = str(key)
            if name.lower() in DROPPED:
                continue
            child = f"{path}.{name}" if path else name
            _check_text(name, ctx.home, child)
            out[key] = _walk(item, ctx, child, exempt or name in ctx.measured)
        return out
    if isinstance(value, list | tuple):
        return [_walk(v, ctx, f"{path}[{i}]", exempt) for i, v in enumerate(value)]
    if isinstance(value, str):
        text = rewrite_url(value, ctx.town)
        _check_text(text, ctx.home, path)
        return text
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, int | float):
        if not exempt and near_home(float(value), ctx.home):
            raise LocationLeak(path)
        return value
    raise TypeError(f"not a JSON value at {path or '<root>'}: {type(value).__name__}")


@dataclass(frozen=True)
class _Context:
    home: HomeLocation
    town: PublicLocation
    measured: frozenset[str]


def redact(
    value: Any,
    home: HomeLocation,
    *,
    town: PublicLocation = TOWN_POINT,
    measured: Collection[str] = (),
) -> Any:
    """A copy of ``value`` without the home position, or ``LocationLeak``. See the module."""
    return _walk(value, _Context(home, town, frozenset(measured)), "", False)
