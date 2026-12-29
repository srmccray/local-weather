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

#: The latest NWS 12-hour narrative (TASK-0019, migration 0008), replaced on each fetch.
forecast_periods = sa.Table(
    "forecast_periods",
    metadata,
    sa.Column("number", sa.Integer, primary_key=True),
    sa.Column("name", sa.String(64), nullable=False),
    sa.Column("start", UtcDateTime(), nullable=False),
    sa.Column("end", UtcDateTime(), nullable=False),
    sa.Column("is_daytime", sa.Boolean, nullable=False),
    sa.Column("temperature_c", sa.Float, nullable=True),
    sa.Column("precip_probability_pct", sa.Float, nullable=True),
    sa.Column("wind_speed_ms", sa.Float, nullable=True),
    sa.Column("wind_dir_deg", sa.Float, nullable=True),
    sa.Column("short_forecast", sa.String(200), nullable=False),
    sa.Column("detailed_forecast", sa.Text, nullable=False),
    sa.Column("issued_at", UtcDateTime(), nullable=True),
)

#: Marine zone text (TASK-0024, migration 0009): each zone's rows replaced per fetch.
marine_periods = sa.Table(
    "marine_periods",
    metadata,
    sa.Column("zone", sa.String(8), primary_key=True),
    sa.Column("number", sa.Integer, primary_key=True),
    sa.Column("name", sa.String(64), nullable=False),
    sa.Column("text", sa.Text, nullable=False),
    sa.Column("issued_at", UtcDateTime(), nullable=True),
)

#: Open-Meteo Marine model hours at the town point's sea cell; a run overwrites its hours.
marine_hours = sa.Table(
    "marine_hours",
    metadata,
    sa.Column("time", UtcDateTime(), primary_key=True),
    sa.Column("wave_height_m", sa.Float, nullable=True),
    sa.Column("wave_period_s", sa.Float, nullable=True),
    sa.Column("wave_dir_deg", sa.Float, nullable=True),
    sa.Column("sst_c", sa.Float, nullable=True),
)

#: The forecast source chosen per variable (TASK-0118, ADR-0035); only the nightly verify job
#: writes it, so the choice changes at most once a day.
forecast_selection = sa.Table(
    "forecast_selection",
    metadata,
    sa.Column("variable", sa.String(16), primary_key=True),
    sa.Column("source", sa.String(32), nullable=False),
    sa.Column("model", sa.String(40), nullable=False),
    sa.Column("bias_c", sa.Float, nullable=False, server_default="0"),
    sa.Column("reason", sa.String(80), nullable=False),
    sa.Column("fallback", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.Column("chosen_at", UtcDateTime, nullable=False),
)
