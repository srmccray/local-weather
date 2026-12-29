"""The SWPC Kp forecast by 3-hour period (TASK-0122, ADR-0036 §1).

Revision ID: 0016
Revises: 0015
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "kp_forecast",
        sa.Column("start", sa.DateTime(timezone=True), primary_key=True),
        sa.Column("kp", sa.Float, nullable=False),
        sa.Column("kind", sa.String(12), nullable=False),
        sa.Column("scale", sa.String(4), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("kp_forecast")
