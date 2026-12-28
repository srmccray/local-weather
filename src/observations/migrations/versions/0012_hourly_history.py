"""Create hourly_history (TASK-0082).

Revision ID: 0012
Revises: 0011
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "hourly_history",
        sa.Column("source", sa.String(32), primary_key=True),
        sa.Column("hour", sa.DateTime(timezone=True), primary_key=True),
        sa.Column("temperature_c", sa.Float, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("hourly_history")
