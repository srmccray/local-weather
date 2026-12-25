"""Home location privacy (ADR-0021).

The precise home location is configuration only: SSM ``/local-weather/prod/HOME_*``
in production, a git-ignored ``.env`` locally, and only the signed-in owner ever sees it
(ADR-0026). Anything written where it may be cached or shared, such as the static read
models, uses :data:`TOWN_POINT`, which is fixed and never derived from the home.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

PUBLIC_LABEL = "Greenbank, WA"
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


#: The fixed town point for read models (ADR-0026); unlike rounding, it reveals nothing.
TOWN_POINT = PublicLocation(PUBLIC_LABEL, TOWN_LAT, TOWN_LON)


def read_model_location(home: HomeLocation) -> PublicLocation:
    """Where read models say the dashboard is: always the town, whatever ``home`` is."""
    del home
    return TOWN_POINT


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
    #: Admiralty Inlet, off the west shore (TASK-0013; PZZ133 covers Saratoga Passage).
    admiralty_zone: str = "PZZ134"
    radar: str = "KATX"
    stations: tuple[str, ...] = ("K0S9", "KNUW", "KPAE")

    @property
    def alert_zones(self) -> tuple[str, ...]:
        """Every zone whose alerts concern Greenbank, fetched in one request."""
        return (
            self.forecast_zone,
            self.county_zone,
            self.marine_zone,
            self.admiralty_zone,
            self.fire_zone,
        )


GREENBANK_NWS = NwsArea()
