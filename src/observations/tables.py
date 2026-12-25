"""SQLAlchemy Core schema for the observation store (ADR-0018). UTC everywhere."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.engine import Dialect


class UtcDateTime(sa.TypeDecorator[datetime]):
    """Timezone-aware UTC in, UTC out, on Postgres ``timestamptz`` and on SQLite."""

    impl = sa.DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("naive datetimes are not stored; pass an aware UTC datetime")
        utc = value.astimezone(UTC)
        return utc.replace(tzinfo=None) if dialect.name == "sqlite" else utc

    def process_result_value(self, value: Any, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


metadata = sa.MetaData()

observations = sa.Table(
    "observations",
    metadata,
    sa.Column("source", sa.String(64), primary_key=True),
    sa.Column("station", sa.String(16), primary_key=True),
    sa.Column("observed_at", UtcDateTime(), primary_key=True),
    sa.Column("kind", sa.String(16), nullable=False, server_default="observed"),
    sa.Column("temperature_c", sa.Float),
    sa.Column("dewpoint_c", sa.Float),
    sa.Column("humidity_pct", sa.Float),
    sa.Column("wind_speed_ms", sa.Float),
    sa.Column("wind_gust_ms", sa.Float),
    sa.Column("wind_dir_deg", sa.Float),
    sa.Column("pressure_hpa", sa.Float),
    sa.Column("sea_level_pressure_hpa", sa.Float),
    sa.Column("visibility_m", sa.Float),
    sa.Column("precip_last_hour_mm", sa.Float),
    sa.Column("description", sa.Text),
    sa.Column("qc", sa.JSON, nullable=False),
    sa.Column("fetched_at", UtcDateTime(), nullable=False),
    sa.Column("revision", sa.Integer, nullable=False),
    sa.Index("ix_observations_station_time", "station", "observed_at"),
)

ingestion_runs = sa.Table(
    "ingestion_runs",
    metadata,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("provider", sa.String(32), nullable=False),
    sa.Column("started_at", UtcDateTime(), nullable=False),
    sa.Column("finished_at", UtcDateTime()),
    sa.Column("rows_inserted", sa.Integer, nullable=False, server_default="0"),
    sa.Column("rows_updated", sa.Integer, nullable=False, server_default="0"),
    sa.Column("status", sa.String(16), nullable=False),
    sa.Column("error", sa.Text),
)
