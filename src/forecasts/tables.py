"""Forecast vintage tables (ADR-0023), on the shared metadata so one Alembic tree covers both."""

from __future__ import annotations

import sqlalchemy as sa

from core.sql import UtcDateTime, metadata
from forecasts.vintages import VALUE_FIELDS

forecast_vintages = sa.Table(
    "forecast_vintages",
    metadata,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("source", sa.String(32), nullable=False),
    sa.Column("model", sa.String(48), nullable=False),
    sa.Column("issued_at", UtcDateTime(), nullable=False),
    sa.Column("fetched_at", UtcDateTime(), nullable=False),
    # SHA-256 of the hours (forecasts.open_meteo.content_hash); migration 0003.
    sa.Column("content_hash", sa.String(64), nullable=True),
    sa.UniqueConstraint("source", "model", "issued_at", name="uq_forecast_vintage"),
)

forecast_hours = sa.Table(
    "forecast_hours",
    metadata,
    sa.Column(
        "vintage_id",
        sa.Integer,
        sa.ForeignKey("forecast_vintages.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    sa.Column("valid_at", UtcDateTime(), primary_key=True),
    *(sa.Column(name, sa.Float) for name in VALUE_FIELDS),
)
