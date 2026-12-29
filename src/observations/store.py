"""Async SQL adapter for the observation store and run ledger (ADR-0018).

Writes for one ingest happen in a single transaction: one database wake per run.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from core.database_url import to_async_url
from observations.aggregate import (
    VALUE_FIELDS,
    ObservationKey,
    ObservationRecord,
    ObservationValues,
    StoredObservation,
    plan_ingest,
)
from observations.tables import ingestion_runs, observations


@dataclass(frozen=True)
class IngestResult:
    run_id: int
    inserted: int
    updated: int
    touched: int


@dataclass(frozen=True)
class RunEntry:
    id: int
    provider: str
    started_at: datetime
    finished_at: datetime | None
    rows_inserted: int
    rows_updated: int
    status: str
    error: str | None
    error_class: str | None = None
    http_status: int | None = None
    attempts: int = 1


def _aware(value: object) -> datetime | None:
    """Aggregates bypass the column type, so SQLite hands back naive or string UTC."""
    if value is None:
        return None
    moment = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def utc_now() -> datetime:
    return datetime.now(UTC)


def to_row(stored: StoredObservation) -> dict[str, Any]:
    record, values = stored.record, stored.record.values
    return {
        "source": record.key.source,
        "station": record.key.station,
        "observed_at": record.key.observed_at,
        **{name: getattr(values, name) for name in VALUE_FIELDS},
        "description": values.description,
        "qc": dict(values.qc),
        "fetched_at": record.fetched_at,
        "revision": stored.revision,
    }


def from_row(row: sa.Row[Any]) -> StoredObservation:
    m = row._mapping
    values = ObservationValues(
        **{name: m[name] for name in VALUE_FIELDS},
        description=m["description"],
        qc=tuple(sorted((m["qc"] or {}).items())),
    )
    key = ObservationKey(m["source"], m["station"], m["observed_at"])
    return StoredObservation(ObservationRecord(key, values, m["fetched_at"]), m["revision"])


async def write_ledger(
    conn: AsyncConnection,
    provider: str,
    started: datetime,
    finished: datetime,
    inserted: int,
    updated: int,
    error: str | None,
    error_class: str | None = None,
    http_status: int | None = None,
) -> int:
    """One ``ingestion_runs`` row; shared by every store that feeds freshness."""
    result = await conn.execute(
        ingestion_runs.insert().values(
            provider=provider,
            started_at=started,
            finished_at=finished,
            rows_inserted=inserted,
            rows_updated=updated,
            status="failed" if error else "succeeded",
            error=error,
            error_class=(error_class or "unknown") if error else None,
            http_status=http_status,
        )
    )
    key = result.inserted_primary_key
    if key is None:
        raise RuntimeError("ingestion_runs insert returned no primary key")
    return int(key[0])


class ObservationStore:
    def __init__(self, engine: AsyncEngine, clock: Callable[[], datetime] = utc_now) -> None:
        self.engine = engine
        self.clock = clock

    @classmethod
    def from_url(cls, url: str, clock: Callable[[], datetime] = utc_now) -> ObservationStore:
        return cls(create_async_engine(to_async_url(url), pool_pre_ping=True), clock)

    async def ping(self) -> bool:
        """``True`` when the database answers ``SELECT 1``; never raises."""
        try:
            async with self.engine.connect() as conn:
                return (await conn.execute(sa.text("SELECT 1"))).scalar_one() == 1
        except Exception:  # noqa: BLE001 - any driver failure means "not healthy"
            return False

    async def dispose(self) -> None:
        await self.engine.dispose()

    async def _existing(
        self, conn: AsyncConnection, keys: set[ObservationKey]
    ) -> dict[ObservationKey, StoredObservation]:
        if not keys:
            return {}
        query = sa.select(observations).where(
            observations.c.station.in_({k.station for k in keys}),
            observations.c.observed_at.between(
                min(k.observed_at for k in keys), max(k.observed_at for k in keys)
            ),
        )
        found = (from_row(r) for r in await conn.execute(query))
        return {s.record.key: s for s in found if s.record.key in keys}

    async def record_observations(
        self, provider: str, records: Iterable[ObservationRecord]
    ) -> IngestResult:
        """Idempotent upsert of ``records`` plus one ``ingestion_runs`` ledger row."""
        batch = list(records)
        started = self.clock()
        try:
            async with self.engine.begin() as conn:
                existing = await self._existing(conn, {r.key for r in batch})
                plan = plan_ingest(existing, batch)
                if plan.inserts:
                    await conn.execute(
                        observations.insert(), [to_row(s) for s in plan.inserts.values()]
                    )
                for key, stored in plan.updates.items():
                    await conn.execute(
                        observations.update()
                        .where(
                            observations.c.source == key.source,
                            observations.c.station == key.station,
                            observations.c.observed_at == key.observed_at,
                        )
                        .values(to_row(stored))
                    )
                run_id = await self._ledger(
                    conn, provider, started, plan.inserted, plan.updated, None
                )
        except Exception as error:
            async with self.engine.begin() as conn:
                await self._ledger(
                    conn, provider, started, 0, 0, f"{type(error).__name__}: {error}"
                )
            raise
        return IngestResult(run_id, plan.inserted, plan.updated, plan.touched)

    async def _ledger(
        self,
        conn: AsyncConnection,
        provider: str,
        started: datetime,
        inserted: int,
        updated: int,
        error: str | None,
    ) -> int:
        return await write_ledger(conn, provider, started, self.clock(), inserted, updated, error)

    async def record_succeeded_run(self, provider: str, started: datetime, inserted: int) -> int:
        """Ledger a successful run of a source this store does not hold rows for."""
        async with self.engine.begin() as conn:
            return await self._ledger(conn, provider, started, inserted, 0, None)

    async def record_failed_run(
        self,
        provider: str,
        error: str,
        error_class: str | None = None,
        http_status: int | None = None,
    ) -> int:
        """Ledger a run that wrote nothing (every fetch failed), so freshness can show it.

        ``error`` is a description without a message (``providers.retry.describe``)."""
        started = self.clock()
        async with self.engine.begin() as conn:
            return await write_ledger(
                conn, provider, started, self.clock(), 0, 0, error, error_class, http_status
            )

    async def annotate_last_run(
        self, provider: str, attempts: int, http_status: int | None
    ) -> None:
        """Record the attempts and last HTTP status on the provider's newest run (TASK-0108).

        The collector calls it after a source that retried, or that failed with a status."""
        newest = (
            sa.select(sa.func.max(ingestion_runs.c.id))
            .where(ingestion_runs.c.provider == provider)
            .scalar_subquery()
        )
        values: dict[str, int] = {"attempts": attempts}
        if http_status is not None:
            values["http_status"] = http_status
        async with self.engine.begin() as conn:
            await conn.execute(
                ingestion_runs.update().where(ingestion_runs.c.id == newest).values(**values)
            )

    async def last_success(self, provider: str) -> datetime | None:
        query = sa.select(sa.func.max(ingestion_runs.c.started_at)).where(
            ingestion_runs.c.provider == provider, ingestion_runs.c.status == "succeeded"
        )
        async with self.engine.connect() as conn:
            value = await conn.scalar(query)
        return _aware(value)

    async def newest_runs(self, provider: str, limit: int) -> list[RunEntry]:
        """The provider's newest ledger runs, newest first (TASK-0110)."""
        query = (
            sa.select(ingestion_runs)
            .where(ingestion_runs.c.provider == provider)
            .order_by(ingestion_runs.c.id.desc())
            .limit(limit)
        )
        async with self.engine.connect() as conn:
            return [RunEntry(**r._mapping) for r in await conn.execute(query)]

    async def newest_status(self, provider: str) -> str | None:
        """The status of the provider's newest ledger run, if it has one (TASK-0109)."""
        query = (
            sa.select(ingestion_runs.c.status)
            .where(ingestion_runs.c.provider == provider)
            .order_by(ingestion_runs.c.id.desc())
            .limit(1)
        )
        async with self.engine.connect() as conn:
            value = await conn.scalar(query)
        return None if value is None else str(value)

    async def newest_observed_at(self, source_prefix: str) -> datetime | None:
        """Newest ``observed_at`` across every station whose source starts with the prefix."""
        query = sa.select(sa.func.max(observations.c.observed_at)).where(
            observations.c.source.startswith(source_prefix, autoescape=True)
        )
        async with self.engine.connect() as conn:
            value = await conn.scalar(query)
        return _aware(value)

    async def observations_since(
        self, station: str, since: datetime, limit: int = 500
    ) -> Sequence[StoredObservation]:
        query = (
            sa.select(observations)
            .where(observations.c.station == station, observations.c.observed_at >= since)
            .order_by(observations.c.observed_at, observations.c.source)
            .limit(limit)
        )
        async with self.engine.connect() as conn:
            return [from_row(r) for r in await conn.execute(query)]

    async def count(self) -> int:
        async with self.engine.connect() as conn:
            total = await conn.scalar(sa.select(sa.func.count()).select_from(observations))
        return int(total or 0)

    async def recent_runs(self, limit: int = 20) -> list[RunEntry]:
        query = sa.select(ingestion_runs).order_by(ingestion_runs.c.id.desc()).limit(limit)
        async with self.engine.connect() as conn:
            return [RunEntry(**r._mapping) for r in await conn.execute(query)]
