"""Sun times from the NOAA Solar Calculator equations (TASK-0022). Pure; no dependency.

Times are UTC. An event is found for the solar day that starts at the date's 00:00 UTC
shifted by longitude, which for this coast is the local calendar day. Each event is
iterated twice: the declination and equation of time are re-evaluated at the
estimated event time. That keeps the result within about a minute of the NOAA
calculator at mid latitudes. An event the sun never reaches (polar day or night) is
``None``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

SUNRISE_ZENITH = 90.833  # the geometric horizon plus refraction and the solar radius
CIVIL_ZENITH = 96.0
#: Astronomical twilight ends when the sun is 18° below the horizon (TASK-0123).
ASTRONOMICAL_ZENITH = 108.0
GOLDEN_LOW = -4.0  # golden hour: the sun between these elevations
GOLDEN_HIGH = 6.0
ITERATIONS = 2


def _julian_century(at: datetime) -> float:
    jd = at.timestamp() / 86400.0 + 2440587.5
    return (jd - 2451545.0) / 36525.0


def sun_position(at: datetime) -> tuple[float, float]:
    """(declination in degrees, equation of time in minutes) at ``at``."""
    t = _julian_century(at)
    l0 = (280.46646 + t * (36000.76983 + 0.0003032 * t)) % 360
    m = 357.52911 + t * (35999.05029 - 0.0001537 * t)
    e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)
    mr = math.radians(m)
    center = (
        math.sin(mr) * (1.914602 - t * (0.004817 + 0.000014 * t))
        + math.sin(2 * mr) * (0.019993 - 0.000101 * t)
        + math.sin(3 * mr) * 0.000289
    )
    omega = math.radians(125.04 - 1934.136 * t)
    apparent = math.radians(l0 + center - 0.00569 - 0.00478 * math.sin(omega))
    mean_obliquity = 23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60
    obliquity = math.radians(mean_obliquity + 0.00256 * math.cos(omega))
    declination = math.degrees(math.asin(math.sin(obliquity) * math.sin(apparent)))
    y = math.tan(obliquity / 2) ** 2
    l0r = math.radians(l0)
    eq_time = 4 * math.degrees(
        y * math.sin(2 * l0r)
        - 2 * e * math.sin(mr)
        + 4 * e * y * math.sin(mr) * math.cos(2 * l0r)
        - 0.5 * y * y * math.sin(4 * l0r)
        - 1.25 * e * e * math.sin(2 * mr)
    )
    return declination, eq_time


def elevation(at: datetime, lat: float, lon: float) -> float:
    """The sun's geometric elevation in degrees (no refraction)."""
    declination, eq_time = sun_position(at)
    utc = at.astimezone(UTC)
    minutes = utc.hour * 60 + utc.minute + utc.second / 60 + utc.microsecond / 6e7
    hour_angle = math.radians(((minutes + eq_time + 4 * lon) % 1440) / 4 - 180)
    phi, delta = math.radians(lat), math.radians(declination)
    cos_zenith = math.sin(phi) * math.sin(delta) + math.cos(phi) * math.cos(delta) * math.cos(
        hour_angle
    )
    return 90 - math.degrees(math.acos(max(-1.0, min(1.0, cos_zenith))))


def _midnight(day: date) -> datetime:
    return datetime.combine(day, time(0), tzinfo=UTC)


def solar_noon(day: date, lon: float) -> datetime:
    start = _midnight(day)
    at = start + timedelta(minutes=720 - 4 * lon)
    for _ in range(ITERATIONS):
        at = start + timedelta(minutes=720 - 4 * lon - sun_position(at)[1])
    return at


def _event(day: date, lat: float, lon: float, zenith: float, rising: bool) -> datetime | None:
    start = _midnight(day)
    at = solar_noon(day, lon)
    for _ in range(ITERATIONS + 1):
        declination, eq_time = sun_position(at)
        phi, delta = math.radians(lat), math.radians(declination)
        cos_h = math.cos(math.radians(zenith)) / (math.cos(phi) * math.cos(delta)) - math.tan(
            phi
        ) * math.tan(delta)
        if not -1.0 <= cos_h <= 1.0:
            return None
        h = math.degrees(math.acos(cos_h))
        noon = 720 - 4 * lon - eq_time
        at = start + timedelta(minutes=noon - 4 * h if rising else noon + 4 * h)
    return at


@dataclass(frozen=True)
class SolarEvents:
    day: date
    civil_dawn: datetime | None
    sunrise: datetime | None
    solar_noon: datetime
    sunset: datetime | None
    civil_dusk: datetime | None
    golden_morning: tuple[datetime, datetime] | None
    golden_evening: tuple[datetime, datetime] | None
    day_length_s: int | None
    #: ``None`` when the sun never reaches −18°, as around the June solstice at 48° N.
    astronomical_dawn: datetime | None = None
    astronomical_dusk: datetime | None = None


def _span(a: datetime | None, b: datetime | None) -> tuple[datetime, datetime] | None:
    return (a, b) if a is not None and b is not None else None


def solar_events(day: date, lat: float, lon: float) -> SolarEvents:
    sunrise = _event(day, lat, lon, SUNRISE_ZENITH, rising=True)
    sunset = _event(day, lat, lon, SUNRISE_ZENITH, rising=False)
    low, high = 90 - GOLDEN_LOW, 90 - GOLDEN_HIGH
    return SolarEvents(
        day=day,
        civil_dawn=_event(day, lat, lon, CIVIL_ZENITH, rising=True),
        sunrise=sunrise,
        solar_noon=solar_noon(day, lon),
        sunset=sunset,
        civil_dusk=_event(day, lat, lon, CIVIL_ZENITH, rising=False),
        golden_morning=_span(
            _event(day, lat, lon, low, rising=True), _event(day, lat, lon, high, rising=True)
        ),
        golden_evening=_span(
            _event(day, lat, lon, high, rising=False), _event(day, lat, lon, low, rising=False)
        ),
        day_length_s=(round((sunset - sunrise).total_seconds()) if sunrise and sunset else None),
        astronomical_dawn=_event(day, lat, lon, ASTRONOMICAL_ZENITH, rising=True),
        astronomical_dusk=_event(day, lat, lon, ASTRONOMICAL_ZENITH, rising=False),
    )


def day_length_change_s(day: date, lat: float, lon: float) -> int | None:
    """Today's day length minus yesterday's, in seconds."""
    today = solar_events(day, lat, lon).day_length_s
    before = solar_events(day - timedelta(days=1), lat, lon).day_length_s
    return today - before if today is not None and before is not None else None
