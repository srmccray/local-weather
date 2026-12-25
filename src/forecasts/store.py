"""Append-only SQL adapter for forecast vintages (ADR-0023), sharing the collector's engine."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from forecasts.open_meteo import content_hash
from forecasts.tables import forecast_hours, forecast_vintages
from forecasts.vintages import VALUE_FIELDS, ForecastHour, Vintage


def _aware(value: object) -> datetime | None:
    if value is None:
        return None
    moment = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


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


def _hour_row(vintage_id: int, hour: ForecastHour) -> dict[str, Any]:
    return {
        "vintage_id": vintage_id,
        "valid_at": hour.valid_at,
        **{name: getattr(hour, name) for name in VALUE_FIELDS},
    }


def _hour(m: Any) -> ForecastHour:
    return ForecastHour(m["valid_at"], **{name: m[name] for name in VALUE_FIELDS})
