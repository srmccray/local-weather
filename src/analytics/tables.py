"""SQL tables of the analytics context (TASK-0057)."""

from __future__ import annotations

import sqlalchemy as sa

from core.sql import UtcDateTime, metadata

#: The latest verification run only: each run replaces every row. ``metric`` is ``mae_c``
#: or ``bias_c``. The window and its stations ride on every row of the run.
verification_scores = sa.Table(
    "verification_scores",
    metadata,
    sa.Column("source", sa.String(32), primary_key=True),
    sa.Column("model", sa.String(40), primary_key=True),
    sa.Column("lead_h", sa.Integer, primary_key=True),
    sa.Column("metric", sa.String(16), primary_key=True),
    sa.Column("value", sa.Float, nullable=False),
    sa.Column("n", sa.Integer, nullable=False),
    sa.Column("computed_at", UtcDateTime, nullable=False),
    sa.Column("window_days", sa.Integer, nullable=False),
    sa.Column("window_start", sa.Date, nullable=False),
    sa.Column("window_end", sa.Date, nullable=False),
    sa.Column("days_with_pairs", sa.Integer, nullable=False),
    sa.Column("stations", sa.String(64), nullable=False, server_default=""),
)
