"""Read-only queries behind the Data Explorer (TASK-0075, ADR-0028).

Narrow selects only: ``(time, value)`` for one station and column, the station summary, and
the run ledger for a window. Bucketing happens in ``analytics.series``, the same code on
SQLite in tests and Postgres in prod.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from observations.tables import ingestion_runs, observations


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


@dataclass(frozen=True)
class StationSummary:
    station: str
    first: datetime
    last: datetime
    n: int
    #: Columns with at least one non-null value.
    variables: tuple[str, ...]


@dataclass(frozen=True)
class LedgerRun:
    provider: str
    started_at: datetime
    status: str
    attempts: int = 1


@dataclass(frozen=True)
class RunDetail:
    id: int
    provider: str
    started_at: datetime
    finished_at: datetime | None
    status: str
    rows_inserted: int
    rows_updated: int


class ExploreStore:
    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine

    async def series_rows(
        self, station: str, column: str, start: datetime, end: datetime
    ) -> list[tuple[datetime, float | None]]:
        """``(observed_at, value)`` for one station in ``[start, end]``, from any source."""
        value = observations.c[column]
        query = (
            sa.select(observations.c.observed_at, value)
            .where(
                observations.c.station == station,
                observations.c.observed_at >= start,
                observations.c.observed_at <= end,
                value.is_not(None),
            )
            .order_by(observations.c.observed_at)
        )
        async with self.engine.connect() as conn:
            return [(_aware(t), v) for t, v in await conn.execute(query)]

    async def wind_rows(
        self, station: str, start: datetime, end: datetime
    ) -> list[tuple[datetime, float | None, float | None]]:
        """``(observed_at, wind_speed_ms, wind_dir_deg)`` for one station in ``[start, end]``."""
        query = (
            sa.select(
                observations.c.observed_at,
                observations.c.wind_speed_ms,
                observations.c.wind_dir_deg,
            )
            .where(
                observations.c.station == station,
                observations.c.observed_at >= start,
                observations.c.observed_at <= end,
                observations.c.wind_speed_ms.is_not(None),
            )
            .order_by(observations.c.observed_at)
        )
        async with self.engine.connect() as conn:
            return [(_aware(t), s, d) for t, s, d in await conn.execute(query)]

    async def stations(self, columns: tuple[str, ...]) -> list[StationSummary]:
        """Every station with its first and last report and the ``columns`` it has filled."""
        counts = [sa.func.count(observations.c[c]).label(c) for c in columns]
        query = (
            sa.select(
                observations.c.station,
                sa.func.min(observations.c.observed_at),
                sa.func.max(observations.c.observed_at),
                sa.func.count(),
                *counts,
            )
            .group_by(observations.c.station)
            .order_by(observations.c.station)
        )
        async with self.engine.connect() as conn:
            rows = (await conn.execute(query)).all()
        return [
            StationSummary(
                station=r[0],
                first=_aware(r[1]),
                last=_aware(r[2]),
                n=r[3],
                variables=tuple(c for c, n in zip(columns, r[4:], strict=True) if n),
            )
            for r in rows
        ]

    async def runs_between(self, start: datetime, end: datetime) -> list[LedgerRun]:
        """Ledger runs that started in ``[start, end)``."""
        query = (
            sa.select(
                ingestion_runs.c.provider,
                ingestion_runs.c.started_at,
                ingestion_runs.c.status,
                ingestion_runs.c.attempts,
            )
            .where(ingestion_runs.c.started_at >= start, ingestion_runs.c.started_at < end)
            .order_by(ingestion_runs.c.started_at)
        )
        async with self.engine.connect() as conn:
            return [LedgerRun(p, _aware(t), s, a or 1) for p, t, s, a in await conn.execute(query)]

    async def record(self, station: str, at: datetime) -> dict[str, Any] | None:
        """The stored observation row for ``station`` at exactly ``at`` (first source by name)."""
        query = (
            sa.select(observations)
            .where(observations.c.station == station, observations.c.observed_at == at)
            .order_by(observations.c.source)
            .limit(1)
        )
        async with self.engine.connect() as conn:
            row = (await conn.execute(query)).mappings().first()
        if row is None:
            return None
        out = dict(row)
        for name in ("observed_at", "fetched_at"):
            out[name] = _aware(out[name])
        return out

    async def run_near(self, provider: str, at: datetime, within: timedelta) -> RunDetail | None:
        """The ledger run of ``provider`` that started closest to ``at``, within ``within``."""
        query = sa.select(
            ingestion_runs.c.id,
            ingestion_runs.c.provider,
            ingestion_runs.c.started_at,
            ingestion_runs.c.finished_at,
            ingestion_runs.c.status,
            ingestion_runs.c.rows_inserted,
            ingestion_runs.c.rows_updated,
        ).where(
            ingestion_runs.c.provider == provider,
            ingestion_runs.c.started_at >= at - within,
            ingestion_runs.c.started_at <= at + within,
        )
        async with self.engine.connect() as conn:
            rows = [
                RunDetail(i, p, _aware(s), None if f is None else _aware(f), st, ins, upd)
                for i, p, s, f, st, ins, upd in await conn.execute(query)
            ]
        return min(rows, key=lambda r: abs(r.started_at - at), default=None)
