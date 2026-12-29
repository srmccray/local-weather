"""SQLAlchemy Core schema for the observation store (ADR-0018). UTC everywhere."""

from __future__ import annotations

import sqlalchemy as sa

from core.sql import UtcDateTime, metadata

__all__ = ["UtcDateTime", "ingestion_runs", "metadata", "observations"]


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
    #: The exception's type and any HTTP status, never its message (TASK-0108, ADR-0033 §3).
    sa.Column("error", sa.Text),
    sa.Column("error_class", sa.String(16)),
    sa.Column("http_status", sa.Integer),
    sa.Column("attempts", sa.Integer, nullable=False, server_default="1"),
)


#: Hourly air quality by source and parameter (TASK-0015); kept forever, ~170 rows a day.
air_quality = sa.Table(
    "air_quality",
    metadata,
    sa.Column("source", sa.String(32), primary_key=True),
    sa.Column("time", UtcDateTime, primary_key=True),
    sa.Column("parameter", sa.String(16), primary_key=True),
    sa.Column("aqi", sa.Integer, nullable=True),
    sa.Column("concentration", sa.Float, nullable=True),
    sa.Column("site", sa.String(120), nullable=True),
)
