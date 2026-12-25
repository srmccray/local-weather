"""Provider-neutral normalized records (ADR-0022): SI units, UTC, provenance on every record."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class GridPoint:
    office: str
    grid_x: int
    grid_y: int
    forecast_zone: str
    county_zone: str
    fire_zone: str
    radar: str
    time_zone: str


@dataclass(frozen=True)
class Observation:
    """One station report. Values: degC, %, m/s, degrees, hPa, m, mm. Missing stays None."""

    source: str
    station: str
    observed_at: datetime
    temperature_c: float | None
    dewpoint_c: float | None
    humidity_pct: float | None
    wind_speed_ms: float | None
    wind_gust_ms: float | None
    wind_dir_deg: float | None
    pressure_hpa: float | None
    sea_level_pressure_hpa: float | None
    visibility_m: float | None
    precip_last_hour_mm: float | None
    description: str | None
    kind: str = "observed"
    qc: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ForecastPeriod:
    source: str
    issued_at: datetime | None
    start: datetime
    end: datetime
    name: str
    is_daytime: bool
    temperature_c: float | None
    dewpoint_c: float | None
    humidity_pct: float | None
    precip_probability_pct: float | None
    wind_speed_ms: float | None
    wind_dir_deg: float | None
    short_forecast: str
    detailed_forecast: str
    kind: str = "forecast"


@dataclass(frozen=True)
class Alert:
    id: str
    source: str
    event: str
    status: str
    message_type: str
    severity: str
    urgency: str
    certainty: str
    headline: str | None
    description: str | None
    instruction: str | None
    area: str
    zones: tuple[str, ...]
    sent: datetime | None
    effective: datetime | None
    onset: datetime | None
    expires: datetime | None
    ends: datetime | None
    #: CAP ids this message updates or cancels (TASK-0013).
    references: tuple[str, ...] = ()
