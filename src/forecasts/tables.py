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

#: NWS alerts by CAP id (TASK-0013, migration 0004). Content never changes per id;
#: only ``last_seen_at`` moves, which is how the active set is read back.
alerts = sa.Table(
    "alerts",
    metadata,
    sa.Column("id", sa.String(200), primary_key=True),
    sa.Column("event", sa.String(100), nullable=False),
    sa.Column("status", sa.String(16), nullable=False),
    sa.Column("message_type", sa.String(16), nullable=False),
    sa.Column("severity", sa.String(16), nullable=False),
    sa.Column("urgency", sa.String(16), nullable=False),
    sa.Column("certainty", sa.String(16), nullable=False),
    sa.Column("headline", sa.Text, nullable=True),
    sa.Column("description", sa.Text, nullable=True),
    sa.Column("instruction", sa.Text, nullable=True),
    sa.Column("area", sa.Text, nullable=False),
    sa.Column("zones", sa.JSON, nullable=False),
    sa.Column("references", sa.JSON, nullable=False),
    sa.Column("sent", UtcDateTime(), nullable=True),
    sa.Column("effective", UtcDateTime(), nullable=True),
    sa.Column("onset", UtcDateTime(), nullable=True),
    sa.Column("expires", UtcDateTime(), nullable=True),
    sa.Column("ends", UtcDateTime(), nullable=True),
    sa.Column("first_seen_at", UtcDateTime(), nullable=False),
    sa.Column("last_seen_at", UtcDateTime(), nullable=False, index=True),
)

#: One row: when the alert feed was last read, even when it was empty. Without it an
#: alert that left the feed would look active until another alert arrived.
alert_feed = sa.Table(
    "alert_feed",
    metadata,
    sa.Column("id", sa.Integer, primary_key=True),
    sa.Column("last_fetch_at", UtcDateTime(), nullable=False),
)
