"""SQL adapter for NWS alerts (TASK-0013): upsert by CAP id, read active set and history."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import fields, replace
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from forecasts.alerts import AlertRecord, active
from forecasts.tables import alert_feed, alerts

COLUMNS = tuple(f.name for f in fields(AlertRecord))


def _aware(value: object) -> datetime | None:
    if value is None:
        return None
    moment = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


class AlertStore:
    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine

    async def record(self, records: Sequence[AlertRecord], fetched_at: datetime) -> int:
        """Upsert one fetch: new ids are inserted, known ids get ``last_seen_at``."""
        ids = [r.id for r in records]
        async with self.engine.begin() as conn:
            known = (
                set((await conn.scalars(sa.select(alerts.c.id).where(alerts.c.id.in_(ids)))).all())
                if ids
                else set()
            )
            new = [
                _row(replace(r, first_seen_at=fetched_at, last_seen_at=fetched_at))
                for r in records
                if r.id not in known
            ]
            if new:
                await conn.execute(alerts.insert(), new)
            if known:
                await conn.execute(
                    alerts.update().where(alerts.c.id.in_(known)).values(last_seen_at=fetched_at)
                )
            feed = alert_feed.update().where(alert_feed.c.id == 1)
            if (await conn.execute(feed.values(last_fetch_at=fetched_at))).rowcount == 0:
                await conn.execute(alert_feed.insert().values(id=1, last_fetch_at=fetched_at))
        return len(new)

    async def latest_fetch(self) -> datetime | None:
        async with self.engine.connect() as conn:
            return _aware(await conn.scalar(sa.select(alert_feed.c.last_fetch_at)))

    async def active(self, now: datetime) -> list[AlertRecord]:
        """The active set (``forecasts.alerts.active``) as of the latest fetch."""
        latest = await self.latest_fetch()
        if latest is None:
            return []
        async with self.engine.connect() as conn:
            rows = await conn.execute(sa.select(alerts).where(alerts.c.last_seen_at == latest))
            current = [_record(r._mapping) for r in rows]
        return active(current, latest, now)

    async def history(self, since: datetime | None = None, limit: int = 100) -> list[AlertRecord]:
        """Every stored alert, newest ``sent`` first."""
        query = sa.select(alerts).order_by(alerts.c.sent.desc(), alerts.c.id).limit(limit)
        if since is not None:
            query = query.where(alerts.c.sent >= since)
        async with self.engine.connect() as conn:
            return [_record(r._mapping) for r in await conn.execute(query)]


def _row(record: AlertRecord) -> dict[str, Any]:
    row = {name: getattr(record, name) for name in COLUMNS}
    row["zones"], row["references"] = list(record.zones), list(record.references)
    return row


def _record(m: Any) -> AlertRecord:
    values = {name: m[name] for name in COLUMNS}
    values["zones"], values["references"] = tuple(m["zones"]), tuple(m["references"])
    return AlertRecord(**values)
