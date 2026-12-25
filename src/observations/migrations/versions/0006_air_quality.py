"""Create air_quality (TASK-0015).

Revision ID: 0006
Revises: 0005
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "air_quality",
        sa.Column("source", sa.String(32), primary_key=True),
        sa.Column("time", sa.DateTime(timezone=True), primary_key=True),
        sa.Column("parameter", sa.String(16), primary_key=True),
        sa.Column("aqi", sa.Integer, nullable=True),
        sa.Column("concentration", sa.Float, nullable=True),
        sa.Column("site", sa.String(120), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("air_quality")
