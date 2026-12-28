"""Add soil_temp_6cm_c to forecast_hours (TASK-0083).

Revision ID: 0013
Revises: 0012
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("forecast_hours", sa.Column("soil_temp_6cm_c", sa.Float, nullable=True))


def downgrade() -> None:
    op.drop_column("forecast_hours", "soil_temp_6cm_c")
