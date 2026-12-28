"""Create verification_scores (TASK-0057).

Revision ID: 0011
Revises: 0010
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "verification_scores",
        sa.Column("source", sa.String(32), primary_key=True),
        sa.Column("model", sa.String(40), primary_key=True),
        sa.Column("lead_h", sa.Integer, primary_key=True),
        sa.Column("metric", sa.String(16), primary_key=True),
        sa.Column("value", sa.Float, nullable=False),
        sa.Column("n", sa.Integer, nullable=False),
        sa.Column("computed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("window_days", sa.Integer, nullable=False),
        sa.Column("window_start", sa.Date, nullable=False),
        sa.Column("window_end", sa.Date, nullable=False),
        sa.Column("days_with_pairs", sa.Integer, nullable=False),
        sa.Column("stations", sa.String(64), nullable=False, server_default=""),
    )


def downgrade() -> None:
    op.drop_table("verification_scores")
