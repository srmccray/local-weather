"""Create forecast_vintages and forecast_hours (TASK-0012).

Revision ID: 0002
Revises: 0001
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)
VALUES = (
    "temperature_c",
    "dewpoint_c",
    "humidity_pct",
    "wind_speed_ms",
    "wind_gust_ms",
    "wind_dir_deg",
    "precip_probability_pct",
    "precip_mm",
    "sky_cover_pct",
)


def upgrade() -> None:
    op.create_table(
        "forecast_vintages",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("source", sa.String(32), nullable=False),
        sa.Column("model", sa.String(48), nullable=False),
        sa.Column("issued_at", TZ, nullable=False),
        sa.Column("fetched_at", TZ, nullable=False),
        sa.UniqueConstraint("source", "model", "issued_at", name="uq_forecast_vintage"),
    )
    op.create_table(
        "forecast_hours",
        sa.Column(
            "vintage_id",
            sa.Integer,
            sa.ForeignKey("forecast_vintages.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("valid_at", TZ, primary_key=True),
        *(sa.Column(name, sa.Float) for name in VALUES),
    )


def downgrade() -> None:
    op.drop_table("forecast_hours")
    op.drop_table("forecast_vintages")
