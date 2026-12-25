"""Create forecast_periods, the latest NWS 12-hour narrative (TASK-0019).

Revision ID: 0008
Revises: 0007
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

TZ = sa.DateTime(timezone=True)

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "forecast_periods",
        sa.Column("number", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(64), nullable=False),
        sa.Column("start", TZ, nullable=False),
        sa.Column("end", TZ, nullable=False),
        sa.Column("is_daytime", sa.Boolean, nullable=False),
        sa.Column("temperature_c", sa.Float, nullable=True),
        sa.Column("precip_probability_pct", sa.Float, nullable=True),
        sa.Column("wind_speed_ms", sa.Float, nullable=True),
        sa.Column("wind_dir_deg", sa.Float, nullable=True),
        sa.Column("short_forecast", sa.String(200), nullable=False),
        sa.Column("detailed_forecast", sa.Text, nullable=False),
        sa.Column("issued_at", TZ, nullable=True),
    )


def downgrade() -> None:
    op.drop_table("forecast_periods")
