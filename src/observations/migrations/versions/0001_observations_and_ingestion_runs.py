"""Create observations and ingestion_runs (TASK-0010).

Revision ID: 0001
Revises:
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "observations",
        sa.Column("source", sa.String(64), primary_key=True),
        sa.Column("station", sa.String(16), primary_key=True),
        sa.Column("observed_at", TZ, primary_key=True),
        sa.Column("kind", sa.String(16), nullable=False, server_default="observed"),
        *(
            sa.Column(name, sa.Float)
            for name in (
                "temperature_c",
                "dewpoint_c",
                "humidity_pct",
                "wind_speed_ms",
                "wind_gust_ms",
                "wind_dir_deg",
                "pressure_hpa",
                "sea_level_pressure_hpa",
                "visibility_m",
                "precip_last_hour_mm",
            )
        ),
        sa.Column("description", sa.Text),
        sa.Column("qc", sa.JSON, nullable=False),
        sa.Column("fetched_at", TZ, nullable=False),
        sa.Column("revision", sa.Integer, nullable=False),
    )
    op.create_index("ix_observations_station_time", "observations", ["station", "observed_at"])
    op.create_table(
        "ingestion_runs",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("provider", sa.String(32), nullable=False),
        sa.Column("started_at", TZ, nullable=False),
        sa.Column("finished_at", TZ),
        sa.Column("rows_inserted", sa.Integer, nullable=False, server_default="0"),
        sa.Column("rows_updated", sa.Integer, nullable=False, server_default="0"),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("error", sa.Text),
    )


def downgrade() -> None:
    op.drop_table("ingestion_runs")
    op.drop_index("ix_observations_station_time", table_name="observations")
    op.drop_table("observations")
