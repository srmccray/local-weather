"""Daily rollups of our own observations in the home timezone (TASK-0025). Pure.

A local day runs from local midnight to the next, so DST days are 23 or 25 hours.
``hourly`` keeps the last report of each local clock hour, keyed by its UTC hour so the
two 01:00 hours of a fall-back night both count. Highs and lows come from every report,
so short peaks between hourly reports are kept; the mean comes from the hourly samples. Rain is
each hour's largest report (``hourly_rain``), because the last report is often a
five-minute one that carries none (TASK-0117).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

#: The hero's airport preference (TASK-0017); C1035 is a 5-minute CWOP site.
STATIONS = ("K0S9", "KNUW", "KPAE")
MIN_HOURS = 18
#: Degree days are against 65 °F, from the mean of high and low (the NWS definition).
BASE_F = 65.0


@dataclass(frozen=True)
class Sample:
    time: datetime
    temperature_c: float | None = None
    gust_ms: float | None = None
    wind_ms: float | None = None
    precip_mm: float | None = None


@dataclass(frozen=True)
class Rollup:
    day: date
    tmax_c: float | None
    tmin_c: float | None
    tmean_c: float | None
    precip_mm: float | None
    gust_ms: float | None
    hours: int


def local_day(time: datetime, zone: ZoneInfo) -> date:
    return time.astimezone(zone).date()


def local_days(samples: Iterable[Sample], zone: ZoneInfo) -> dict[date, list[Sample]]:
    """Reports grouped by local date, each day in time order."""
    days: dict[date, list[Sample]] = {}
    for s in sorted(samples, key=lambda s: s.time):
        days.setdefault(local_day(s.time, zone), []).append(s)
    return days


def day_bounds(day: date, zone: ZoneInfo) -> tuple[datetime, datetime]:
    """The UTC instants of local midnight starting ``day`` and the next local midnight."""
    start = datetime(day.year, day.month, day.day, tzinfo=zone)
    end = datetime.combine(day + timedelta(days=1), datetime.min.time(), tzinfo=zone)
    # In UTC, so differences and steps are real elapsed time, not wall-clock time.
    return start.astimezone(UTC), end.astimezone(UTC)


def hourly(samples: Sequence[Sample]) -> list[Sample]:
    """The last report in each clock hour, in time order."""
    last: dict[datetime, Sample] = {}
    for s in sorted(samples, key=lambda s: s.time):
        hour = s.time.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
        last[hour] = s
    return [last[h] for h in sorted(last)]


def hourly_rain(samples: Sequence[Sample]) -> dict[datetime, float]:
    """Each clock hour's reported rain: the largest value reported in the hour (TASK-0117).

    The routine METAR covers the whole hour; a SPECI counts only from the last routine
    report, and the five-minute reports carry none, so the largest is the routine one. Hours
    with no report are absent, not dry.
    """
    out: dict[datetime, float] = {}
    for s in samples:
        if s.precip_mm is None:
            continue
        hour = s.time.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
        out[hour] = max(out.get(hour, s.precip_mm), s.precip_mm)
    return out


def _present(values: Iterable[float | None]) -> list[float]:
    return [v for v in values if v is not None]


def roll_up(day: date, samples: Sequence[Sample]) -> Rollup:
    """One local day's high, low, mean, rain, gust and hourly sample count."""
    hours = hourly(samples)
    temps = _present(s.temperature_c for s in samples)
    means = _present(s.temperature_c for s in hours)
    rain = list(hourly_rain(samples).values())
    gusts = _present(s.gust_ms for s in samples) or _present(s.wind_ms for s in samples)
    return Rollup(
        day=day,
        tmax_c=max(temps) if temps else None,
        tmin_c=min(temps) if temps else None,
        tmean_c=round(sum(means) / len(means), 2) if means else None,
        precip_mm=round(sum(rain), 2) if rain else None,
        gust_ms=max(gusts) if gusts else None,
        hours=len(hours),
    )


def pick_station(days_by_station: Mapping[str, Sequence[Sample]]) -> str | None:
    """The first preferred station with ``MIN_HOURS`` hourly samples, else the fullest."""
    counts = {s: len(hourly(v)) for s, v in days_by_station.items() if v}
    for station in STATIONS:
        if counts.get(station, 0) >= MIN_HOURS:
            return station
    if not counts:
        return None
    return max(counts, key=lambda s: (counts[s], -_rank(s)))


def _rank(station: str) -> int:
    return STATIONS.index(station) if station in STATIONS else len(STATIONS)


def c_to_f(c: float) -> float:
    return c * 9 / 5 + 32


def degree_days(tmax_c: float | None, tmin_c: float | None) -> tuple[float | None, float | None]:
    """Heating and cooling degree days (°F-days) against 65 °F, or ``None`` without both."""
    if tmax_c is None or tmin_c is None:
        return None, None
    mean_f = (c_to_f(tmax_c) + c_to_f(tmin_c)) / 2
    return round(max(0.0, BASE_F - mean_f), 1), round(max(0.0, mean_f - BASE_F), 1)
