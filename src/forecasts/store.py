"""Append-only SQL adapter for forecast vintages (ADR-0023), sharing the collector's engine."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from forecasts import retention
from forecasts.open_meteo import content_hash
from forecasts.tables import forecast_hours, forecast_vintages
from forecasts.vintages import VALUE_FIELDS, ForecastHour, Vintage


def _aware(value: object) -> datetime | None:
    if value is None:
        return None
    moment = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


@dataclass(frozen=True)
class PruneResult:
    hours_deleted: int
    vintages_deleted: int


@dataclass(frozen=True)
class ForecastStorage:
    hours_in_window: int
    hours_outside_window: int


class ForecastStore:
    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine

    async def append(self, vintage: Vintage, skip_unchanged: bool = False) -> bool:
        """Store ``vintage`` once; ``False`` when that issuance is already stored.

        With ``skip_unchanged`` (sources that report no run time), a vintage whose
        hours match the model's latest stored vintage is not stored either.
        """
        digest = content_hash(vintage.hours)
        async with self.engine.begin() as conn:
            exists = await conn.scalar(
                sa.select(forecast_vintages.c.id).where(
                    forecast_vintages.c.source == vintage.source,
                    forecast_vintages.c.model == vintage.model,
                    forecast_vintages.c.issued_at == vintage.issued_at,
                )
            )
            if exists is None and skip_unchanged:
                newest = await conn.scalar(
                    sa.select(forecast_vintages.c.content_hash)
                    .where(
                        forecast_vintages.c.source == vintage.source,
                        forecast_vintages.c.model == vintage.model,
                    )
                    .order_by(forecast_vintages.c.issued_at.desc())
                    .limit(1)
                )
                if newest == digest:
                    return False
            if exists is None:
                result = await conn.execute(
                    forecast_vintages.insert().values(
                        source=vintage.source,
                        model=vintage.model,
                        issued_at=vintage.issued_at,
                        fetched_at=vintage.fetched_at,
                        content_hash=digest,
                    )
                )
                vintage_id = int(result.inserted_primary_key[0])  # type: ignore[index]
                if vintage.hours:
                    await conn.execute(
                        forecast_hours.insert(),
                        [_hour_row(vintage_id, hour) for hour in vintage.hours],
                    )
        return exists is None

    async def latest(self, source: str, model: str) -> Vintage | None:
        query = (
            sa.select(forecast_vintages)
            .where(forecast_vintages.c.source == source, forecast_vintages.c.model == model)
            .order_by(forecast_vintages.c.issued_at.desc(), forecast_vintages.c.fetched_at.desc())
            .limit(1)
        )
        async with self.engine.connect() as conn:
            head = (await conn.execute(query)).first()
            if head is None:
                return None
            rows = await conn.execute(
                sa.select(forecast_hours)
                .where(forecast_hours.c.vintage_id == head.id)
                .order_by(forecast_hours.c.valid_at)
            )
            hours = tuple(_hour(r._mapping) for r in rows)
        return Vintage(head.source, head.model, head.issued_at, head.fetched_at, hours)

    async def vintages(self, source: str, model: str) -> list[Vintage]:
        """Every stored vintage of one model, oldest issuance first, with its hours."""
        heads = (
            sa.select(forecast_vintages)
            .where(forecast_vintages.c.source == source, forecast_vintages.c.model == model)
            .order_by(forecast_vintages.c.issued_at)
        )
        async with self.engine.connect() as conn:
            vintages = list(await conn.execute(heads))
            rows = await conn.execute(
                sa.select(forecast_hours)
                .where(forecast_hours.c.vintage_id.in_([v.id for v in vintages]))
                .order_by(forecast_hours.c.vintage_id, forecast_hours.c.valid_at)
            )
            by_vintage: dict[int, list[ForecastHour]] = {}
            for row in rows:
                by_vintage.setdefault(row.vintage_id, []).append(_hour(row._mapping))
        return [
            Vintage(v.source, v.model, v.issued_at, v.fetched_at, tuple(by_vintage.get(v.id, ())))
            for v in vintages
        ]

    async def verification_points(
        self, since: datetime
    ) -> list[tuple[str, str, datetime, datetime, float | None, float | None]]:
        """``(source, model, issued_at, valid_at, temperature_c, precip_probability_pct)``
        for every hour of every vintage issued at or after ``since``: the lean read forecast
        verification needs (TASK-0057, TASK-0058)."""
        v, h = forecast_vintages.c, forecast_hours.c
        query = (
            sa.select(
                v.source,
                v.model,
                v.issued_at,
                h.valid_at,
                h.temperature_c,
                h.precip_probability_pct,
            )
            .join(forecast_vintages, v.id == h.vintage_id)
            .where(v.issued_at >= since)
            .order_by(v.source, v.model, v.issued_at, h.valid_at)
        )
        async with self.engine.connect() as conn:
            return [
                (r[0], r[1], _aware(r[2]) or r[2], _aware(r[3]) or r[3], r[4], r[5])
                for r in await conn.execute(query)
            ]

    async def vintage_count(self, source: str, model: str) -> int:
        query = sa.select(sa.func.count()).where(
            forecast_vintages.c.source == source, forecast_vintages.c.model == model
        )
        async with self.engine.connect() as conn:
            return int(await conn.scalar(query) or 0)

    async def newest_issued_at(self, source: str) -> datetime | None:
        query = sa.select(sa.func.max(forecast_vintages.c.issued_at)).where(
            forecast_vintages.c.source == source
        )
        async with self.engine.connect() as conn:
            return _aware(await conn.scalar(query))

    async def prune(self, now: datetime) -> PruneResult:
        """Compact vintages older than the window to verification leads (TASK-0034)."""
        old = retention.cutoff(now)
        hours, vintages = forecast_hours.c, forecast_vintages.c
        candidates = (
            sa.select(hours.vintage_id, vintages.issued_at, hours.valid_at)
            .join(forecast_vintages, vintages.id == hours.vintage_id)
            .where(vintages.issued_at < old)
        )
        async with self.engine.begin() as conn:
            rows = [(r[0], r[1], r[2]) for r in await conn.execute(candidates)]
            doomed = retention.rows_to_prune(rows, now)
            if doomed:
                await conn.execute(
                    forecast_hours.delete().where(
                        hours.vintage_id == sa.bindparam("v"),
                        hours.valid_at == sa.bindparam("t"),
                    ),
                    [{"v": vintage_id, "t": valid_at} for vintage_id, valid_at in doomed],
                )
            empty = await conn.execute(
                forecast_vintages.delete().where(
                    vintages.issued_at < old,
                    ~sa.exists().where(hours.vintage_id == vintages.id),
                )
            )
        return PruneResult(len(doomed), empty.rowcount or 0)

    async def storage(self, now: datetime) -> ForecastStorage:
        old = retention.cutoff(now)
        count = (
            sa.select(sa.func.count())
            .select_from(forecast_hours.join(forecast_vintages))
            .where(forecast_vintages.c.issued_at < old)
        )
        total = sa.select(sa.func.count()).select_from(forecast_hours)
        async with self.engine.connect() as conn:
            outside = int(await conn.scalar(count) or 0)
            everything = int(await conn.scalar(total) or 0)
        return ForecastStorage(everything - outside, outside)


def _hour_row(vintage_id: int, hour: ForecastHour) -> dict[str, Any]:
    return {
        "vintage_id": vintage_id,
        "valid_at": hour.valid_at,
        **{name: getattr(hour, name) for name in VALUE_FIELDS},
    }


def _hour(m: Any) -> ForecastHour:
    return ForecastHour(m["valid_at"], **{name: m[name] for name in VALUE_FIELDS})
