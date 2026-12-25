"""Create marine_periods and marine_hours (TASK-0024).

Revision ID: 0009
Revises: 0008
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

TZ = sa.DateTime(timezone=True)

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "marine_periods",
        sa.Column("zone", sa.String(8), primary_key=True),
        sa.Column("number", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(64), nullable=False),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("issued_at", TZ, nullable=True),
    )
    op.create_table(
        "marine_hours",
        sa.Column("time", TZ, primary_key=True),
        sa.Column("wave_height_m", sa.Float, nullable=True),
        sa.Column("wave_period_s", sa.Float, nullable=True),
        sa.Column("wave_dir_deg", sa.Float, nullable=True),
        sa.Column("sst_c", sa.Float, nullable=True),
    )


def downgrade() -> None:
    op.drop_table("marine_hours")
    op.drop_table("marine_periods")
