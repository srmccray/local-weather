"""Score stored temperature forecasts against what happened (TASK-0057, PRD-0008). Pure.

Each forecast hour is paired with the observation for the same ``valid_at`` hour: the last
report in that UTC clock hour from the station the history uses for that local day
(``pick_station``). Only leads of 24, 48 and 72 h are scored. A cell needs ``MIN_PAIRS``
pairs before it is ranked; with fewer it is ``pending`` and still reports ``n``.

The forecast is for the town point, but the observation is an airport, so every score
includes the distance between the two. That is the same for every source.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any
from zoneinfo import ZoneInfo

from almanac.rollups import Sample, hourly, hourly_rain, local_days, pick_station
from forecasts.retention import lead_hours
from forecasts.vintages import Vintage

LEADS = (24, 48, 72)
MIN_PAIRS = 24
WINDOW_DAYS = 90


@dataclass(frozen=True)
class ForecastPoint:
    source: str
    model: str
    issued_at: datetime
    valid_at: datetime
    temperature_c: float | None
    #: Probability of precipitation, 0-100 (TASK-0058); ``None`` where the source has none.
    precip_probability_pct: float | None = None


@dataclass(frozen=True)
class Observed:
    station: str
    temperature_c: float | None
    #: The hour's largest ``precip_last_hour_mm`` (TASK-0058, TASK-0117); ``None`` when no
    #: report in the hour carried one. A dry routine ``AO2`` METAR is 0 (``routine_dry``).
    precip_mm: float | None = None


@dataclass(frozen=True)
class Pair:
    source: str
    model: str
    lead_h: int
    valid_at: datetime
    forecast_c: float
    observed_c: float
    station: str


@dataclass(frozen=True)
class Cell:
    source: str
    model: str
    lead_h: int
    mae_c: float
    bias_c: float
    n: int
    rank: int | None

    @property
    def pending(self) -> bool:
        return self.n < MIN_PAIRS


def points(vintages: Iterable[Vintage]) -> list[ForecastPoint]:
    """Every hour of every vintage as a point."""
    return [
        ForecastPoint(
            v.source, v.model, v.issued_at, h.valid_at, h.temperature_c, h.precip_probability_pct
        )
        for v in vintages
        for h in v.hours
    ]


def hour_of(t: datetime) -> datetime:
    return t.astimezone(UTC).replace(minute=0, second=0, microsecond=0)


def observed_by_hour(
    reports: Mapping[str, Sequence[Sample]], zone: ZoneInfo
) -> dict[datetime, Observed]:
    """The chosen station's temperature and rain for each UTC hour, local day by local day."""
    by_day: dict[date, dict[str, list[Sample]]] = {}
    for station, samples in reports.items():
        for day, on_day in local_days(samples, zone).items():
            by_day.setdefault(day, {})[station] = on_day
    out: dict[datetime, Observed] = {}
    for stations in by_day.values():
        chosen = pick_station(stations)
        if chosen is None:
            continue
        rain = hourly_rain(stations[chosen])
        temps = {hour_of(s.time): s.temperature_c for s in hourly(stations[chosen])}
        for hour in sorted(set(rain) | {h for h, c in temps.items() if c is not None}):
            out[hour] = Observed(chosen, temps.get(hour), rain.get(hour))
    return out


def pairs(forecasts: Iterable[ForecastPoint], observed: Mapping[datetime, Observed]) -> list[Pair]:
    """Forecast hours at a scored lead whose ``valid_at`` hour was observed."""
    out = []
    for f in forecasts:
        lead = lead_hours(f.issued_at, f.valid_at)
        seen = observed.get(hour_of(f.valid_at))
        if lead not in LEADS or seen is None or f.temperature_c is None:
            continue
        if seen.temperature_c is None:  # a rain-only report
            continue
        out.append(
            Pair(
                f.source,
                f.model,
                lead,
                f.valid_at,
                f.temperature_c,
                seen.temperature_c,
                seen.station,
            )
        )
    return out


def score(scored: Iterable[Pair]) -> list[Cell]:
    """MAE, bias and ``n`` per source, model and lead, ranked by MAE within each lead."""
    errors: dict[tuple[str, str, int], list[float]] = {}
    for p in scored:
        errors.setdefault((p.source, p.model, p.lead_h), []).append(p.forecast_c - p.observed_c)
    cells = [
        Cell(
            source,
            model,
            lead,
            round(sum(abs(e) for e in errs) / len(errs), 2),
            round(sum(errs) / len(errs), 2),
            len(errs),
            None,
        )
        for (source, model, lead), errs in sorted(errors.items())
    ]
    return rank(cells)


def rank(cells: Sequence[Cell]) -> list[Cell]:
    """Rank 1 is the lowest MAE among each lead's cells with ``MIN_PAIRS`` pairs."""
    ranks: dict[tuple[str, str, int], int] = {}
    for lead in LEADS:
        ready = sorted(
            (c for c in cells if c.lead_h == lead and not c.pending),
            key=lambda c: (c.mae_c, c.source, c.model),
        )
        for i, c in enumerate(ready, start=1):
            ranks[(c.source, c.model, c.lead_h)] = i
    return [
        Cell(
            c.source,
            c.model,
            c.lead_h,
            c.mae_c,
            c.bias_c,
            c.n,
            ranks.get((c.source, c.model, c.lead_h)),
        )
        for c in cells
    ]


def days_with_pairs(scored: Iterable[Pair], zone: ZoneInfo) -> int:
    return len({p.valid_at.astimezone(zone).date() for p in scored})


def document(
    cells: Sequence[Cell],
    window: tuple[date, date],
    days: int,
    stations: Sequence[str],
    rain: Sequence[Mapping[str, Any]] = (),
    rain_not_scored: Sequence[tuple[str, str]] = (),
    rain_skipped_hours: int = 0,
) -> dict[str, Any]:
    """The ``verification.json`` and ``GET /api/v1/verification`` shape. ``rain`` rows come
    from ``analytics.rain_verification`` (TASK-0058)."""
    return {
        "rain": [dict(r) for r in rain],
        "rain_not_scored": [{"source": s, "model": m} for s, m in rain_not_scored],
        "rain_skipped_hours": rain_skipped_hours,
        "window": {"start": window[0], "end": window[1], "days_with_pairs": days},
        "stations": sorted(stations),
        "min_pairs": MIN_PAIRS,
        "temperature": [
            {
                "source": c.source,
                "model": c.model,
                "lead_h": c.lead_h,
                "mae_c": c.mae_c,
                "bias_c": c.bias_c,
                "n": c.n,
                "rank": c.rank,
                "pending": c.pending,
            }
            for c in cells
        ],
    }
