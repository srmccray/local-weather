"""US AQI categories and current air quality (TASK-0015): pure, no I/O.

Open-Meteo's CAMS values are a model; AirNow's are monitor readings. The dashboard
prefers an observed AirNow hour when one is recent and falls back to the model.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

#: EPA bands: (upper bound inclusive, name, colour). Anything above 300 is Hazardous.
CATEGORIES: tuple[tuple[int, str, str], ...] = (
    (50, "Good", "#00E400"),
    (100, "Moderate", "#FFFF00"),
    (150, "Unhealthy for Sensitive Groups", "#FF7E00"),
    (200, "Unhealthy", "#FF0000"),
    (300, "Very Unhealthy", "#8F3F97"),
)
HAZARDOUS = ("Hazardous", "#7E0023")
OBSERVED_MAX_AGE = timedelta(hours=2)
OPEN_METEO = "open-meteo-air"
AIRNOW = "airnow"
#: AirNow's local zone abbreviations -> UTC offset in hours.
ZONES = {"PST": -8, "PDT": -7, "MST": -7, "MDT": -6, "CST": -6, "CDT": -5, "EST": -5, "EDT": -4}
POLLUTANTS = {"PM2.5": "PM2.5", "PM10": "PM10", "OZONE": "OZONE", "O3": "OZONE"}


@dataclass(frozen=True)
class AirReading:
    source: str
    time: datetime
    parameter: str  # "overall", "PM2.5", "PM10" or "OZONE"
    aqi: int | None
    concentration: float | None = None
    site: str | None = None


@dataclass(frozen=True)
class CurrentAir:
    aqi: int
    category: str
    color: str
    kind: str  # "observed" or "modelled"
    source: str
    time: datetime
    dominant: str | None
    site: str | None


def category(aqi: int) -> tuple[str, str]:
    """The EPA ``(name, colour)`` for a US AQI value."""
    if aqi < 0:
        raise ValueError(f"AQI cannot be negative: {aqi}")
    for upper, name, color in CATEGORIES:
        if aqi <= upper:
            return name, color
    return HAZARDOUS


def _int(value: object) -> int | None:
    return None if value is None else round(float(str(value)))


def _float(value: object) -> float | None:
    return None if value is None else float(str(value))


def parse_open_meteo(payload: Mapping[str, Any]) -> list[AirReading]:
    """Per hour: the overall US AQI, and PM2.5/PM10 with their AQI and concentration."""
    hourly = payload.get("hourly", {})
    out = []
    for i, stamp in enumerate(hourly.get("time", ())):
        time = datetime.fromisoformat(stamp).replace(tzinfo=UTC)

        def col(name: str, i: int = i) -> object:
            values = hourly.get(name) or ()
            return values[i] if i < len(values) else None

        out.append(AirReading(OPEN_METEO, time, "overall", _int(col("us_aqi"))))
        out.append(
            AirReading(OPEN_METEO, time, "PM2.5", _int(col("us_aqi_pm2_5")), _float(col("pm2_5")))
        )
        out.append(
            AirReading(OPEN_METEO, time, "PM10", _int(col("us_aqi_pm10")), _float(col("pm10")))
        )
    return out


def airnow_time(row: Mapping[str, Any]) -> datetime:
    """AirNow's local ``dateObserved`` + ``hourObserved`` + ``localTimeZone`` in UTC."""
    zone = str(row["localTimeZone"]).strip().upper()
    if zone not in ZONES:
        raise ValueError(f"unknown AirNow time zone: {zone!r}")
    local = datetime.fromisoformat(f"{row['dateObserved']}T{row['hourObserved']}")
    return (local - timedelta(hours=ZONES[zone])).replace(tzinfo=UTC)


def parse_airnow(rows: Iterable[Mapping[str, Any]]) -> list[AirReading]:
    out = []
    for row in rows:
        parameter = POLLUTANTS.get(str(row.get("parameterName", "")).upper())
        aqi = _int(row.get("nowcastAQI"))
        if parameter is None or aqi is None or aqi < 0:
            continue
        out.append(AirReading(AIRNOW, airnow_time(row), parameter, aqi, site=row.get("siteName")))
    return out


def _of(reading: AirReading, kind: str, dominant: str | None) -> CurrentAir:
    assert reading.aqi is not None
    name, color = category(reading.aqi)
    return CurrentAir(
        reading.aqi, name, color, kind, reading.source, reading.time, dominant, reading.site
    )


def current(readings: Sequence[AirReading], now: datetime) -> CurrentAir | None:
    """A recent AirNow hour (the worst pollutant) if any, else the model's current hour."""
    observed = [r for r in readings if r.source == AIRNOW and r.aqi is not None and r.time <= now]
    if observed:
        newest = max(r.time for r in observed)
        if now - OBSERVED_MAX_AGE <= newest:
            latest = [r for r in observed if r.time == newest]
            worst = max(latest, key=lambda r: (r.aqi or 0, r.parameter))
            return _of(worst, "observed", worst.parameter)
    hour_start = now.replace(minute=0, second=0, microsecond=0)
    modelled = [
        r
        for r in readings
        if r.source == OPEN_METEO
        and r.parameter == "overall"
        and r.aqi is not None
        and hour_start - timedelta(hours=1) <= r.time <= hour_start
    ]
    if not modelled:
        return None
    hour = max(modelled, key=lambda r: r.time)
    parts = [
        r
        for r in readings
        if r.source == OPEN_METEO and r.time == hour.time and r.parameter != "overall" and r.aqi
    ]
    dominant = max(parts, key=lambda r: (r.aqi or 0, r.parameter)).parameter if parts else None
    return _of(hour, "modelled", dominant)


def hourly(readings: Sequence[AirReading], now: datetime, hours: int = 24) -> list[AirReading]:
    """The model's overall AQI for the next ``hours`` hours, from the current hour."""
    start = now.replace(minute=0, second=0, microsecond=0)
    end = start + timedelta(hours=hours)
    return sorted(
        (
            r
            for r in readings
            if r.source == OPEN_METEO
            and r.parameter == "overall"
            and r.aqi is not None
            and start <= r.time < end
        ),
        key=lambda r: r.time,
    )


@dataclass(frozen=True)
class AirSummary:
    current: CurrentAir | None
    #: The latest AirNow reading per pollutant, worst first.
    pollutants: tuple[AirReading, ...]
    #: The model's overall AQI for the next 24 hours.
    hourly: tuple[AirReading, ...]


def summarize(readings: Sequence[AirReading], now: datetime) -> AirSummary:
    observed = [r for r in readings if r.source == AIRNOW and r.time <= now]
    newest: dict[str, AirReading] = {}
    for r in sorted(observed, key=lambda r: r.time):
        newest[r.parameter] = r
    pollutants = sorted(newest.values(), key=lambda r: (-(r.aqi or 0), r.parameter))
    return AirSummary(current(readings, now), tuple(pollutants), tuple(hourly(readings, now)))
