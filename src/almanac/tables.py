"""SQL tables of the almanac context (TASK-0014): tide extremes and water levels."""

from __future__ import annotations

import sqlalchemy as sa

from core.sql import UtcDateTime, metadata

tide_extremes = sa.Table(
    "tide_extremes",
    metadata,
    sa.Column("station", sa.String(16), primary_key=True),
    sa.Column("time", UtcDateTime, primary_key=True),
    sa.Column("kind", sa.String(8), nullable=False),
    sa.Column("height_m", sa.Float, nullable=False),
)

water_levels = sa.Table(
    "water_levels",
    metadata,
    sa.Column("station", sa.String(16), primary_key=True),
    sa.Column("time", UtcDateTime, primary_key=True),
    sa.Column("observed_m", sa.Float, nullable=False),
    sa.Column("predicted_m", sa.Float, nullable=False),
)

#: One row per source and local day (TASK-0016); upserts keep reruns idempotent.
daily_history = sa.Table(
    "daily_history",
    metadata,
    sa.Column("source", sa.String(32), primary_key=True),
    sa.Column("day", sa.Date, primary_key=True),
    sa.Column("station", sa.String(40), nullable=False),
    sa.Column("kind", sa.String(12), nullable=False),
    sa.Column("tmax_c", sa.Float, nullable=True),
    sa.Column("tmin_c", sa.Float, nullable=True),
    sa.Column("precip_mm", sa.Float, nullable=True),
    sa.Column("snow_mm", sa.Float, nullable=True),
    sa.Column("wind_max_ms", sa.Float, nullable=True),
    sa.Column("flags", sa.String(120), nullable=False, server_default=""),
    #: Rollups of our own observations only (TASK-0025, migration 0010).
    sa.Column("tmean_c", sa.Float, nullable=True),
    sa.Column("hours", sa.Integer, nullable=True),
)

daily_normals = sa.Table(
    "daily_normals",
    metadata,
    sa.Column("station", sa.String(40), primary_key=True),
    sa.Column("month", sa.Integer, primary_key=True),
    sa.Column("day", sa.Integer, primary_key=True),
    sa.Column("tmax_c", sa.Float, nullable=True),
    sa.Column("tmin_c", sa.Float, nullable=True),
    sa.Column("precip_mm", sa.Float, nullable=True),
)

backfill_progress = sa.Table(
    "backfill_progress",
    metadata,
    sa.Column("source", sa.String(32), primary_key=True),
    sa.Column("completed_through", sa.Date, nullable=False),
)

#: Hourly 2 m temperature by source and UTC hour, for chill hours (TASK-0082, migration 0012).
hourly_history = sa.Table(
    "hourly_history",
    metadata,
    sa.Column("source", sa.String(32), primary_key=True),
    sa.Column("hour", sa.DateTime(timezone=True), primary_key=True),
    sa.Column("temperature_c", sa.Float, nullable=False),
)

#: SWPC's planetary Kp by 3-hour period (TASK-0122, migration 0016); each fetch upserts.
kp_forecast = sa.Table(
    "kp_forecast",
    metadata,
    sa.Column("start", UtcDateTime, primary_key=True),
    sa.Column("kp", sa.Float, nullable=False),
    sa.Column("kind", sa.String(12), nullable=False),
    sa.Column("scale", sa.String(4), nullable=True),
    sa.Column("fetched_at", UtcDateTime, nullable=False),
)
