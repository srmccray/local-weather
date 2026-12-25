"""Create alerts and alert_feed (TASK-0013).

Revision ID: 0004
Revises: 0003
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "alerts",
        sa.Column("id", sa.String(200), primary_key=True),
        sa.Column("event", sa.String(100), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("message_type", sa.String(16), nullable=False),
        sa.Column("severity", sa.String(16), nullable=False),
        sa.Column("urgency", sa.String(16), nullable=False),
        sa.Column("certainty", sa.String(16), nullable=False),
        sa.Column("headline", sa.Text, nullable=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("instruction", sa.Text, nullable=True),
        sa.Column("area", sa.Text, nullable=False),
        sa.Column("zones", sa.JSON, nullable=False),
        sa.Column("references", sa.JSON, nullable=False),
        sa.Column("sent", TZ, nullable=True),
        sa.Column("effective", TZ, nullable=True),
        sa.Column("onset", TZ, nullable=True),
        sa.Column("expires", TZ, nullable=True),
        sa.Column("ends", TZ, nullable=True),
        sa.Column("first_seen_at", TZ, nullable=False),
        sa.Column("last_seen_at", TZ, nullable=False),
    )
    op.create_index("ix_alerts_last_seen_at", "alerts", ["last_seen_at"])
    op.create_table(
        "alert_feed",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("last_fetch_at", TZ, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("alert_feed")
    op.drop_index("ix_alerts_last_seen_at", table_name="alerts")
    op.drop_table("alerts")
