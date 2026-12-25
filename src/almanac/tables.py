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
