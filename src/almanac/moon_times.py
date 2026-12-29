"""Moonrise and moonset (TASK-0123, ADR-0036 §4). Pure; no dependency.

The Moon's position uses the main periodic terms of Meeus, *Astronomical Algorithms*,
chapter 47: the 22 largest longitude terms, the 13 largest latitude terms and the 13
largest distance terms. That is good to about 0.3°, which puts rise and set within a few
minutes. Rise and set are when the geocentric altitude crosses the Moon's standard
altitude, ``0.7275 × parallax − 0.5667°`` (about +0.125°): refraction and the semidiameter
lower it, and parallax raises it (Meeus chapter 15).

A day can lack a rise or a set, because the Moon rises about 50 minutes later each day.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

DELTA_T_S = 69.0
J2000 = 2451545.0
EARTH_RADIUS_KM = 6378.14
#: The search step and the bisection's final precision.
STEP = timedelta(minutes=10)
PRECISION = timedelta(seconds=20)

# (D, M, M', F, coefficient) for longitude (sin, 1e-6 °) and distance (cos, 1e-3 km).
_LR = (
    (0, 0, 1, 0, 6288774, -20905355),
    (2, 0, -1, 0, 1274027, -3699111),
    (2, 0, 0, 0, 658314, -2955968),
    (0, 0, 2, 0, 213618, -569925),
    (0, 1, 0, 0, -185116, 48888),
    (0, 0, 0, 2, -114332, -3149),
    (2, 0, -2, 0, 58793, 246158),
    (2, -1, -1, 0, 57066, -152138),
    (2, 0, 1, 0, 53322, -170733),
    (2, -1, 0, 0, 45758, -204586),
    (0, 1, -1, 0, -40923, -129620),
    (1, 0, 0, 0, -34720, 108743),
    (0, 1, 1, 0, -30383, 104755),
    (2, 0, 0, -2, 15327, 10321),
    (0, 0, 1, 2, -12528, 0),
    (0, 0, 1, -2, 10980, 79661),
    (4, 0, -1, 0, 10675, -34782),
    (0, 0, 3, 0, 10034, -23210),
    (4, 0, -2, 0, 8548, -21636),
    (2, 1, -1, 0, -7888, 24208),
    (2, 1, 0, 0, -6766, 30824),
    (1, 0, -1, 0, -5163, -8379),
)
# (D, M, M', F, coefficient) for latitude (sin, 1e-6 °).
_B = (
    (0, 0, 0, 1, 5128122),
    (0, 0, 1, 1, 280602),
    (0, 0, 1, -1, 277693),
    (2, 0, 0, -1, 173237),
    (2, 0, -1, 1, 55413),
    (2, 0, -1, -1, 46271),
    (2, 0, 0, 1, 32573),
    (0, 0, 2, 1, 17198),
    (2, 0, 1, -1, 9266),
    (0, 0, 2, -1, 8822),
    (2, -1, 0, -1, 8216),
    (2, 0, -2, -1, 4324),
    (2, 0, 1, 1, 4200),
)


@dataclass(frozen=True)
class MoonPosition:
    """Geocentric right ascension and declination (degrees) and distance (km)."""

    right_ascension: float
    declination: float
    distance_km: float


@dataclass(frozen=True)
class MoonEvents:
    day: date
    moonrise: datetime | None
    moonset: datetime | None


def _jd(at: datetime) -> float:
    return at.timestamp() / 86400.0 + 2440587.5


def moon_position(at: datetime) -> MoonPosition:
    t = (_jd(at) + DELTA_T_S / 86400 - J2000) / 36525.0
    lp = 218.3164477 + 481267.88123421 * t
    d = math.radians(297.8501921 + 445267.1114034 * t)
    m = math.radians(357.5291092 + 35999.0502909 * t)
    mp = math.radians(134.9633964 + 477198.8675055 * t)
    f = math.radians(93.2720950 + 483202.0175233 * t)
    e = 1 - 0.002516 * t

    def scale(m_mult: int) -> float:
        return e ** abs(m_mult)

    sl = sr = sb = 0.0
    for kd, km, kmp, kf, cl, cr in _LR:
        arg = kd * d + km * m + kmp * mp + kf * f
        sl += cl * scale(km) * math.sin(arg)
        sr += cr * scale(km) * math.cos(arg)
    for kd, km, kmp, kf, cb in _B:
        sb += cb * scale(km) * math.sin(kd * d + km * m + kmp * mp + kf * f)
    lam = math.radians(lp + sl / 1e6)
    beta = math.radians(sb / 1e6)
    eps = math.radians(23.439291 - 0.0130042 * t)
    ra = math.atan2(math.sin(lam) * math.cos(eps) - math.tan(beta) * math.sin(eps), math.cos(lam))
    dec = math.asin(math.sin(beta) * math.cos(eps) + math.cos(beta) * math.sin(eps) * math.sin(lam))
    return MoonPosition(math.degrees(ra) % 360, math.degrees(dec), 385000.56 + sr / 1000)


def _sidereal(at: datetime) -> float:
    """Greenwich mean sidereal time, degrees."""
    jd = _jd(at)
    t = (jd - J2000) / 36525.0
    return (280.46061837 + 360.98564736629 * (jd - J2000) + 0.000387933 * t * t) % 360


def moon_altitude(at: datetime, lat: float, lon: float) -> float:
    """The Moon's geocentric altitude in degrees (no refraction or parallax)."""
    pos = moon_position(at)
    hour_angle = math.radians(_sidereal(at) + lon - pos.right_ascension)
    phi, delta = math.radians(lat), math.radians(pos.declination)
    sin_alt = math.sin(phi) * math.sin(delta) + math.cos(phi) * math.cos(delta) * math.cos(
        hour_angle
    )
    return math.degrees(math.asin(max(-1.0, min(1.0, sin_alt))))


def standard_altitude(at: datetime) -> float:
    """The altitude at which the Moon's upper limb meets the horizon (Meeus ch. 15)."""
    parallax = math.degrees(math.asin(EARTH_RADIUS_KM / moon_position(at).distance_km))
    return 0.7275 * parallax - 0.5667


def _above(at: datetime, lat: float, lon: float) -> float:
    return moon_altitude(at, lat, lon) - standard_altitude(at)


def _crossing(a: datetime, b: datetime, lat: float, lon: float) -> datetime:
    """Bisect ``[a, b]``, where ``_above`` changes sign, to ``PRECISION``."""
    fa = _above(a, lat, lon)
    while b - a > PRECISION:
        mid = a + (b - a) / 2
        fm = _above(mid, lat, lon)
        if (fm > 0) == (fa > 0):
            a, fa = mid, fm
        else:
            b = mid
    return a + (b - a) / 2


def moon_events(day: date, lat: float, lon: float, zone: ZoneInfo) -> MoonEvents:
    """The first moonrise and the first moonset in ``day``'s local midnight to midnight."""
    start = datetime.combine(day, time(), zone).astimezone(UTC)
    end = datetime.combine(day + timedelta(days=1), time(), zone).astimezone(UTC)
    rise = setting = None
    at, before = start, _above(start, lat, lon)
    while at < end and (rise is None or setting is None):
        nxt = min(at + STEP, end)
        after = _above(nxt, lat, lon)
        if before <= 0 < after and rise is None:
            rise = _crossing(at, nxt, lat, lon)
        elif before > 0 >= after and setting is None:
            setting = _crossing(at, nxt, lat, lon)
        at, before = nxt, after
    return MoonEvents(day, rise, setting)


def moon_up_spans(
    start: datetime, end: datetime, lat: float, lon: float
) -> list[tuple[datetime, datetime]]:
    """The spans of ``[start, end)`` with the Moon above the horizon (TASK-0124)."""
    spans: list[tuple[datetime, datetime]] = []
    at, before = start, _above(start, lat, lon)
    rose: datetime | None = start if before > 0 else None
    while at < end:
        nxt = min(at + STEP, end)
        after = _above(nxt, lat, lon)
        if before <= 0 < after:
            rose = _crossing(at, nxt, lat, lon)
        elif before > 0 >= after and rose is not None:
            spans.append((rose, _crossing(at, nxt, lat, lon)))
            rose = None
        at, before = nxt, after
    if rose is not None:
        spans.append((rose, end))
    return spans
