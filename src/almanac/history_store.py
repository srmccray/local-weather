"""SQL adapter for daily history (TASK-0016): idempotent writes and resumable progress."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict
from datetime import date

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from almanac.history import DailyNormal, DailyRecord
from almanac.tables import backfill_progress, daily_history, daily_normals

#: Rows per INSERT; keeps one statement well under SQLite's variable limit.
BATCH = 500


def _row(record: DailyRecord) -> dict[str, object]:
    row = asdict(record)
    row["flags"] = ",".join(record.flags)
    return row


def _record(row: sa.Row[tuple[object, ...]]) -> DailyRecord:
    m = row._mapping
    flags = tuple(f for f in str(m["flags"] or "").split(",") if f)
    return DailyRecord(
        m["source"], m["station"], m["day"], m["kind"], m["tmax_c"], m["tmin_c"],
        m["precip_mm"], m["snow_mm"], m["wind_max_ms"], flags,
        m.get("tmean_c"), m.get("hours"),
    )  # fmt: skip


class HistoryStore:
    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine

    async def record(self, source: str, records: Sequence[DailyRecord], through: date) -> int:
        """Replace ``source``'s rows for these days and advance its progress, atomically."""
        days = sorted({r.day for r in records})
        async with self.engine.begin() as conn:
            if days:
                await conn.execute(
                    daily_history.delete().where(
                        daily_history.c.source == source,
                        daily_history.c.day.between(days[0], days[-1]),
                    )
                )
                rows = [_row(r) for r in records]
                for i in range(0, len(rows), BATCH):
                    await conn.execute(daily_history.insert(), rows[i : i + BATCH])
            progress = backfill_progress.update().where(backfill_progress.c.source == source)
            if (await conn.execute(progress.values(completed_through=through))).rowcount == 0:
                await conn.execute(
                    backfill_progress.insert().values(source=source, completed_through=through)
                )
        return len(records)

    async def completed_through(self, source: str) -> date | None:
        query = sa.select(backfill_progress.c.completed_through).where(
            backfill_progress.c.source == source
        )
        async with self.engine.connect() as conn:
            value: date | None = await conn.scalar(query)
        return value

    async def record_normals(self, normals: Sequence[DailyNormal]) -> int:
        if not normals:
            return 0
        station = normals[0].station
        async with self.engine.begin() as conn:
            await conn.execute(daily_normals.delete().where(daily_normals.c.station == station))
            await conn.execute(daily_normals.insert(), [asdict(n) for n in normals])
        return len(normals)

    async def has_normals(self, station: str) -> bool:
        query = sa.select(sa.func.count()).where(daily_normals.c.station == station)
        async with self.engine.connect() as conn:
            return bool(await conn.scalar(query))

    async def day(self, day: date) -> list[DailyRecord]:
        query = sa.select(daily_history).where(daily_history.c.day == day)
        async with self.engine.connect() as conn:
            rows = (await conn.execute(query.order_by(daily_history.c.source))).all()
        return [_record(r) for r in rows]

    async def between(self, start: date, end: date) -> list[DailyRecord]:
        """Every source's rows for ``start`` to ``end`` inclusive, by day then source."""
        query = sa.select(daily_history).where(daily_history.c.day.between(start, end))
        order = (daily_history.c.day, daily_history.c.source)
        async with self.engine.connect() as conn:
            rows = (await conn.execute(query.order_by(*order))).all()
        return [_record(r) for r in rows]

    async def same_day(self, source: str, month: int, day: int) -> list[DailyRecord]:
        """One source's rows for a calendar date in every year (Coupeville's records)."""
        query = sa.select(daily_history).where(
            daily_history.c.source == source,
            sa.extract("month", daily_history.c.day) == month,
            sa.extract("day", daily_history.c.day) == day,
        )
        async with self.engine.connect() as conn:
            rows = (await conn.execute(query.order_by(daily_history.c.day))).all()
        return [_record(r) for r in rows]

    async def water_year_totals(
        self, source: str, through: tuple[int, int] | None = None
    ) -> dict[int, tuple[float, int]]:
        """Water year -> (rain total, days with a value), optionally only October 1 to
        ``through`` (month, day) in each year. Aggregated in SQL (TASK-0027)."""
        col = daily_history.c
        month = sa.cast(sa.extract("month", col.day), sa.Integer)
        dom = sa.cast(sa.extract("day", col.day), sa.Integer)
        year = sa.cast(sa.extract("year", col.day), sa.Integer)
        wy = year + sa.case((month >= 10, 1), else_=0)
        where = [col.source == source]
        if through is not None:
            m, d = through
            upto = sa.or_(month < m, sa.and_(month == m, dom <= d))
            where.append(sa.and_(month >= 10, upto) if m >= 10 else sa.or_(month >= 10, upto))
        query = (
            sa.select(wy.label("wy"), sa.func.sum(col.precip_mm), sa.func.count(col.precip_mm))
            .where(*where)
            .group_by(wy)
        )
        async with self.engine.connect() as conn:
            rows = (await conn.execute(query)).all()
        return {int(w): (float(total or 0.0), int(n)) for w, total, n in rows}

    async def normals(self, station: str) -> dict[tuple[int, int], DailyNormal]:
        """A station's normals keyed by ``(month, day)``."""
        query = sa.select(daily_normals).where(daily_normals.c.station == station)
        async with self.engine.connect() as conn:
            rows = (await conn.execute(query)).all()
        return {(r.month, r.day): DailyNormal(**r._mapping) for r in rows}

    async def normal(self, station: str, month: int, day: int) -> DailyNormal | None:
        query = sa.select(daily_normals).where(
            daily_normals.c.station == station,
            daily_normals.c.month == month,
            daily_normals.c.day == day,
        )
        async with self.engine.connect() as conn:
            row = (await conn.execute(query)).first()
        return DailyNormal(**row._mapping) if row else None

    async def counts(self) -> dict[str, int]:
        query = sa.select(daily_history.c.source, sa.func.count()).group_by(daily_history.c.source)
        async with self.engine.connect() as conn:
            return {source: int(n) for source, n in (await conn.execute(query)).all()}

    async def daily_series(
        self, source: str, column: str, start: date, end: date
    ) -> list[tuple[date, float]]:
        """``(day, value)`` for one history source and column, for the Data Explorer."""
        value = daily_history.c[column]
        query = (
            sa.select(daily_history.c.day, value)
            .where(
                daily_history.c.source == source,
                daily_history.c.day.between(start, end),
                value.is_not(None),
            )
            .order_by(daily_history.c.day)
        )
        async with self.engine.connect() as conn:
            return [(d, v) for d, v in await conn.execute(query)]

    async def sources(
        self, columns: Sequence[str]
    ) -> list[tuple[str, date, date, int, tuple[str, ...]]]:
        """Each history source: first and last day, row count, and the ``columns`` it fills."""
        counts = [sa.func.count(daily_history.c[c]) for c in columns]
        query = (
            sa.select(
                daily_history.c.source,
                sa.func.min(daily_history.c.day),
                sa.func.max(daily_history.c.day),
                sa.func.count(),
                *counts,
            )
            .group_by(daily_history.c.source)
            .order_by(daily_history.c.source)
        )
        async with self.engine.connect() as conn:
            rows = (await conn.execute(query)).all()
        return [
            (r[0], r[1], r[2], r[3], tuple(c for c, n in zip(columns, r[4:], strict=True) if n))
            for r in rows
        ]
