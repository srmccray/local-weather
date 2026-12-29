"""The Data Explorer's owner-only query API (TASK-0075, ADR-0028).

- ``GET /api/v1/series``: one variable for up to 4 stations, as raw points or M4 buckets.
- ``GET /api/v1/coverage``: ingestion runs by provider and hour, with late and missed slots.
- ``GET /api/v1/stations``: what the store holds, for the explorer's pickers.

All three are read-only and mounted under the owner router; responses are private, cached
for a minute.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel

from almanac.history_store import HistoryStore
from analytics import coverage as cov
from analytics import series as ser
from analytics import wind_rose as wr
from ingestion.scheduler_policy import SOURCES
from observations.explore_store import ExploreStore

CACHE = "private, max-age=60"


class PointOut(BaseModel):
    t: datetime
    v: float


class BucketOut(BaseModel):
    t: datetime
    min: float
    max: float
    mean: float
    first: float
    last: float
    n: int


class StationSeries(BaseModel):
    station: str
    n: int
    #: Raw points when ``n <= buckets``; otherwise ``null`` and ``buckets`` is set.
    points: list[PointOut] | None
    buckets: list[BucketOut] | None


class SeriesOut(BaseModel):
    variable: str
    unit: str
    #: ``observations`` or ``daily`` (``daily_history``, where a station is a history source).
    kind: str
    start: datetime
    end: datetime
    buckets: int
    series: list[StationSeries]


class CellOut(BaseModel):
    t: datetime
    #: Runs that started this hour, by ledger status (``succeeded``, ``failed``, ...).
    counts: dict[str, int]
    late: int
    missed: bool


class ProviderOut(BaseModel):
    provider: str
    #: Expected hours between runs; ``null`` for providers with no schedule (replays).
    cadence_h: float | None
    hours: list[CellOut]


class CoverageOut(BaseModel):
    start: datetime
    end: datetime
    providers: list[ProviderOut]


class SectorOut(BaseModel):
    sector: str
    #: The sector's centre, degrees from north.
    deg: float
    #: Hours per speed bin, in ``WindRoseOut.bins_ms`` order.
    hours: list[int]


class WindRoseOut(BaseModel):
    station: str
    start: datetime
    end: datetime
    #: Hours with a speed report; ``calm`` (< 0.5 m/s) and ``variable`` (no direction) are
    #: counted apart from the sectors.
    hours: int
    calm: int
    variable: int
    #: Lower edges of the speed bins, m/s.
    bins_ms: list[float]
    sectors: list[SectorOut]


class StationOut(BaseModel):
    station: str
    #: ``observations`` for stations, ``daily`` for history sources.
    kind: str
    first: datetime
    last: datetime
    n: int
    variables: list[str]


def _refuse(reason: str | None) -> None:
    if reason is not None:
        raise HTTPException(422, reason)


def _midnight(day: date) -> datetime:
    return datetime.combine(day, time(), tzinfo=UTC)


def _utc(t: datetime) -> datetime:
    return t if t.tzinfo else t.replace(tzinfo=UTC)


def _series_out(s: ser.Series) -> StationSeries:
    return StationSeries(
        station=s.station,
        n=s.n,
        points=None if s.points is None else [PointOut(t=p.t, v=p.v) for p in s.points],
        buckets=None if s.buckets is None else [BucketOut(**b.__dict__) for b in s.buckets],
    )


def build_explorer_router(observations: ExploreStore, history: HistoryStore) -> APIRouter:
    router = APIRouter(tags=["explorer"])
    cadences = {s.name: s.cadence for s in SOURCES}

    @router.get("/series", response_model=SeriesOut)
    async def get_series(
        response: Response,
        variable: str,
        station: Annotated[list[str], Query(min_length=1, max_length=ser.MAX_STATIONS)],
        start: Annotated[datetime, Query(alias="from")],
        end: Annotated[datetime, Query(alias="to")],
        buckets: int = 300,
    ) -> SeriesOut:
        """One variable for up to 4 stations over ``[from, to]``. Each station is raw points
        when it has no more rows than ``buckets`` (at most 1,000), else M4 buckets.
        Observations span at most 400 days; ``daily.*`` variables any range."""
        start, end = _utc(start), _utc(end)
        _refuse(ser.check_range(variable, start, end, buckets))
        column = ser.column(variable)
        out = []
        for name in dict.fromkeys(station):
            if ser.is_daily(variable):
                days = await history.daily_series(name, column, start.date(), end.date())
                rows: list[tuple[datetime, float | None]] = [(_midnight(d), v) for d, v in days]
            else:
                rows = await observations.series_rows(name, column, start, end)
            out.append(_series_out(ser.series(name, rows, start, end, buckets)))
        response.headers["Cache-Control"] = CACHE
        return SeriesOut(
            variable=variable,
            unit=ser.VARIABLES[variable],
            kind="daily" if ser.is_daily(variable) else "observations",
            start=start,
            end=end,
            buckets=buckets,
            series=out,
        )

    @router.get("/coverage", response_model=CoverageOut)
    async def get_coverage(
        response: Response,
        start: Annotated[datetime, Query(alias="from")],
        end: Annotated[datetime, Query(alias="to")],
    ) -> CoverageOut:
        """Runs per provider per UTC hour over ``[from, to)`` (at most 31 days): counts by
        status, runs that came more than half a cadence late, and due slots with no run."""
        start, end = _utc(start), _utc(end)
        _refuse(cov.check_range(start, end))
        anchor = max(cadences.values()) + cov.JITTER
        runs = await observations.runs_between(start - anchor, end)
        result = cov.coverage(
            (cov.Run(r.provider, r.started_at, r.status, r.attempts) for r in runs),
            cadences,
            start,
            end,
        )
        response.headers["Cache-Control"] = CACHE
        return CoverageOut(
            start=start,
            end=end,
            providers=[
                ProviderOut(
                    provider=p.provider,
                    cadence_h=p.cadence_h,
                    hours=[
                        CellOut(t=c.t, counts=c.counts, late=c.late, missed=c.missed)
                        for c in p.hours
                    ],
                )
                for p in result
            ],
        )

    @router.get("/wind-rose", response_model=WindRoseOut)
    async def get_wind_rose(
        response: Response,
        station: str,
        start: Annotated[datetime, Query(alias="from")],
        end: Annotated[datetime, Query(alias="to")],
    ) -> WindRoseOut:
        """Hours by direction (16 sectors) and speed bin for one station over ``[from, to]``
        (at most 400 days). Each UTC hour's reports are averaged first."""
        start, end = _utc(start), _utc(end)
        _refuse(ser.check_range("wind_speed_ms", start, end, 1))
        result = wr.rose(await observations.wind_rows(station, start, end))
        response.headers["Cache-Control"] = CACHE
        return WindRoseOut(
            station=station,
            start=start,
            end=end,
            hours=result.hours,
            calm=result.calm,
            variable=result.variable,
            bins_ms=list(wr.BINS),
            sectors=[
                SectorOut(sector=name, deg=i * wr.WIDTH, hours=list(result.counts[i]))
                for i, name in enumerate(wr.SECTORS)
            ],
        )

    @router.get("/stations", response_model=list[StationOut])
    async def get_stations(response: Response) -> list[StationOut]:
        """Observation stations and daily-history sources, with their spans and variables."""
        columns = tuple(ser.OBSERVATION_VARIABLES)
        daily_columns = tuple(ser.column(v) for v in ser.DAILY_VARIABLES)
        out = [
            StationOut(
                station=s.station,
                kind="observations",
                first=s.first,
                last=s.last,
                n=s.n,
                variables=list(s.variables),
            )
            for s in await observations.stations(columns)
        ]
        for source, first, last, n, filled in await history.sources(daily_columns):
            out.append(
                StationOut(
                    station=source,
                    kind="daily",
                    first=_midnight(first),
                    last=_midnight(last) + timedelta(days=1) - timedelta(seconds=1),
                    n=n,
                    variables=[f"daily.{c}" for c in filled],
                )
            )
        response.headers["Cache-Control"] = CACHE
        return out

    return router
