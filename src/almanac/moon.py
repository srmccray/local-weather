"""Moon phase and the next principal phases (TASK-0022). Pure; no dependency.

``phase`` uses the Moon's mean elongation and the phase angle of Meeus chapter 48.
``next_phases`` uses the chapter 49 algorithm with its principal periodic terms, which
put each phase within two minutes of the published times. Terms that move a phase by
under about 15 s between 1900 and 2100 are left out: the t² and higher secular terms,
the planetary arguments and the smallest quarter corrections. Times are UTC: the TT to UT
difference (about 69 s) is subtracted.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

SYNODIC_DAYS = 29.530588853
DELTA_T_S = 69.0
J2000 = 2451545.0
NAMES = (
    "New Moon",
    "Waxing Crescent",
    "First Quarter",
    "Waxing Gibbous",
    "Full Moon",
    "Waning Gibbous",
    "Last Quarter",
    "Waning Crescent",
)
PRINCIPAL = {"new": 0.0, "first_quarter": 0.25, "full": 0.5, "last_quarter": 0.75}


def _jd(at: datetime) -> float:
    return at.timestamp() / 86400.0 + 2440587.5


def _from_jde(jde: float) -> datetime:
    seconds = (jde - 2440587.5) * 86400.0 - DELTA_T_S
    return datetime(1970, 1, 1, tzinfo=UTC) + timedelta(seconds=seconds)


def _sin(deg: float) -> float:
    return math.sin(math.radians(deg))


def _cos(deg: float) -> float:
    return math.cos(math.radians(deg))


@dataclass(frozen=True)
class MoonPhase:
    age_days: float  # mean elongation as days of a mean synodic month, in [0, 29.53)
    illumination: float  # the illuminated fraction of the disc, in [0, 1]
    name: str


def phase(at: datetime) -> MoonPhase:
    t = (_jd(at) - J2000) / 36525.0
    d = (297.8501921 + 445267.1114034 * t) % 360
    m = 357.5291092 + 35999.0502909 * t
    mp = 134.9633964 + 477198.8675055 * t
    i = (
        180
        - d
        - 6.289 * _sin(mp)
        + 2.1 * _sin(m)
        - 1.274 * _sin(2 * d - mp)
        - 0.658 * _sin(2 * d)
        - 0.214 * _sin(2 * mp)
        - 0.11 * _sin(d)
    )
    illumination = min(1.0, max(0.0, (1 + _cos(i)) / 2))
    age = d / 360 * SYNODIC_DAYS
    return MoonPhase(
        age_days=min(age, math.nextafter(SYNODIC_DAYS, 0)),
        illumination=round(illumination, 4),
        name=NAMES[int(((d + 22.5) % 360) // 45)],
    )


def _phase_jde(k: float) -> float:
    """Meeus 49: the time of the phase with lunation number ``k`` (fraction 0, .25, .5, .75)."""
    jde = 2451550.09766 + 29.530588861 * k
    e = 1 - 0.002516 * k / 1236.85
    m = 2.5534 + 29.10535670 * k
    mp = 201.5643 + 385.81693528 * k
    f = 160.7108 + 390.67050284 * k
    om = 124.7746 - 1.56375588 * k
    fraction = round((k % 1) * 4) / 4
    if fraction in (0.0, 0.5):
        new = fraction == 0.0
        jde += (
            (-0.40720 if new else -0.40614) * _sin(mp)
            + (0.17241 if new else 0.17302) * e * _sin(m)
            + (0.01608 if new else 0.01614) * _sin(2 * mp)
            + (0.01039 if new else 0.01043) * _sin(2 * f)
            + (0.00739 if new else 0.00734) * e * _sin(mp - m)
            - (0.00514 if new else 0.00515) * e * _sin(mp + m)
            + (0.00208 if new else 0.00209) * e * e * _sin(2 * m)
            - 0.00111 * _sin(mp - 2 * f)
            - 0.00057 * _sin(mp + 2 * f)
            + 0.00056 * e * _sin(2 * mp + m)
            - 0.00042 * _sin(3 * mp)
            - 0.00017 * _sin(om)
        )
    else:
        jde += (
            -0.62801 * _sin(mp)
            + 0.17172 * e * _sin(m)
            - 0.01183 * e * _sin(mp + m)
            + 0.00862 * _sin(2 * mp)
            + 0.00804 * _sin(2 * f)
            + 0.00454 * e * _sin(mp - m)
            + 0.00204 * e * e * _sin(2 * m)
            - 0.00180 * _sin(mp - 2 * f)
            - 0.00070 * _sin(mp + 2 * f)
            - 0.00040 * _sin(3 * mp)
            - 0.00034 * e * _sin(2 * mp - m)
            - 0.00017 * _sin(om)
        )
        w = 0.00306 - 0.00038 * e * _cos(m) + 0.00026 * _cos(mp)
        jde += w if fraction == 0.25 else -w
    return jde


def _next(at: datetime, fraction: float) -> datetime:
    k = math.floor((_jd(at) - 2451550.09766) / 29.530588861) + fraction - 1
    while _from_jde(_phase_jde(k)) <= at:
        k += 1
    return _from_jde(_phase_jde(k))


def next_phases(at: datetime) -> dict[str, datetime]:
    """The next new, first quarter, full and last quarter moon strictly after ``at``."""
    return {name: _next(at, fraction) for name, fraction in PRINCIPAL.items()}
