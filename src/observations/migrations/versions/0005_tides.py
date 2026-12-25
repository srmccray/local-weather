"""Create tide_extremes and water_levels (TASK-0014).

Revision ID: 0005
Revises: 0004
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "tide_extremes",
        sa.Column("station", sa.String(16), primary_key=True),
        sa.Column("time", TZ, primary_key=True),
        sa.Column("kind", sa.String(8), nullable=False),
        sa.Column("height_m", sa.Float, nullable=False),
    )
    op.create_table(
        "water_levels",
        sa.Column("station", sa.String(16), primary_key=True),
        sa.Column("time", TZ, primary_key=True),
        sa.Column("observed_m", sa.Float, nullable=False),
        sa.Column("predicted_m", sa.Float, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("water_levels")
    op.drop_table("tide_extremes")
