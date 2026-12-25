"""Create daily_history, daily_normals and backfill_progress (TASK-0016).

Revision ID: 0007
Revises: 0006
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "daily_history",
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
    )
    op.create_index("ix_daily_history_day", "daily_history", ["day"])
    op.create_table(
        "daily_normals",
        sa.Column("station", sa.String(40), primary_key=True),
        sa.Column("month", sa.Integer, primary_key=True),
        sa.Column("day", sa.Integer, primary_key=True),
        sa.Column("tmax_c", sa.Float, nullable=True),
        sa.Column("tmin_c", sa.Float, nullable=True),
        sa.Column("precip_mm", sa.Float, nullable=True),
    )
    op.create_table(
        "backfill_progress",
        sa.Column("source", sa.String(32), primary_key=True),
        sa.Column("completed_through", sa.Date, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("backfill_progress")
    op.drop_table("daily_normals")
    op.drop_index("ix_daily_history_day", table_name="daily_history")
    op.drop_table("daily_history")
