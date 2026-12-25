"""Home location privacy (ADR-0021).

The precise home location is configuration only: SSM ``/local-weather/prod/HOME_*``
in production, a git-ignored ``.env`` locally. Code that answers anonymous requests
must go through :func:`public_projection`, which rounds to 2 decimals (~1 km) and
labels the result with the town name.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

PUBLIC_LABEL = "Greenbank, WA"
PUBLIC_DECIMALS = 2
# Town-level defaults, used when no precise location is configured.
TOWN_LAT = 48.09
TOWN_LON = -122.58
TOWN_ELEVATION_M = 50.0


def validate_latitude(value: float) -> float:
    if not math.isfinite(value) or not -90.0 <= value <= 90.0:
        raise ValueError("latitude must be a finite number in [-90, 90]")
    return value


def validate_longitude(value: float) -> float:
    if not math.isfinite(value) or not -180.0 <= value <= 180.0:
        raise ValueError("longitude must be a finite number in [-180, 180]")
    return value


def coarsen(value: float) -> float:
    """Round to the public precision; never returns ``-0.0``."""
    return round(value, PUBLIC_DECIMALS) + 0.0


@dataclass(frozen=True)
class HomeLocation:
    """The precise location. ``repr`` hides the coordinates so they never reach logs."""

    latitude: float = field(repr=False)
    longitude: float = field(repr=False)
    elevation_m: float = field(default=TOWN_ELEVATION_M, repr=False)

    def __post_init__(self) -> None:
        validate_latitude(self.latitude)
        validate_longitude(self.longitude)


@dataclass(frozen=True)
class PublicLocation:
    label: str
    latitude: float
    longitude: float


def public_projection(home: HomeLocation) -> PublicLocation:
    return PublicLocation(PUBLIC_LABEL, coarsen(home.latitude), coarsen(home.longitude))


@dataclass(frozen=True)
class NwsArea:
    """Public NWS identifiers for Greenbank; they are town-level by nature."""

    office: str = "SEW"
    grid_x: int = 121
    grid_y: int = 92
    forecast_zone: str = "WAZ333"
    county_zone: str = "WAC029"
    fire_zone: str = "WAZ653"
    marine_zone: str = "PZZ133"
    radar: str = "KATX"
    stations: tuple[str, ...] = ("K0S9", "KNUW", "KPAE")


GREENBANK_NWS = NwsArea()
