"""Add tmean_c and hours to daily_history for the nws-observed rollups (TASK-0025).

Revision ID: 0010
Revises: 0009
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("daily_history", sa.Column("tmean_c", sa.Float, nullable=True))
    op.add_column("daily_history", sa.Column("hours", sa.Integer, nullable=True))


def downgrade() -> None:
    op.drop_column("daily_history", "hours")
    op.drop_column("daily_history", "tmean_c")
