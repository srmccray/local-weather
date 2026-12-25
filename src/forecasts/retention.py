"""Forecast retention (TASK-0034): compact old vintages down to verification lead times.

A vintage issued in the last 30 days keeps every hour. An older one keeps only the
hours whose lead time (``valid_at - issued_at``, rounded to the hour) is one that
forecast verification scores (PRD-0008). Rows inside the window are never touched.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from datetime import datetime, timedelta

WINDOW = timedelta(days=30)
VERIFICATION_LEADS: frozenset[int] = frozenset({6, 12, 24, 48, 72, 120, 168})
HOUR_SECONDS = 3600


def cutoff(now: datetime) -> datetime:
    """Vintages issued before this are outside the window."""
    if now.tzinfo is None:
        raise ValueError("retention times must be timezone-aware")
    return now - WINDOW


def lead_hours(issued_at: datetime, valid_at: datetime) -> int:
    """Lead time in whole hours, half-hours rounding up."""
    return math.floor((valid_at - issued_at).total_seconds() / HOUR_SECONDS + 0.5)


def keeps(issued_at: datetime, valid_at: datetime, now: datetime) -> bool:
    return issued_at >= cutoff(now) or lead_hours(issued_at, valid_at) in VERIFICATION_LEADS


def rows_to_prune(
    rows: Iterable[tuple[int, datetime, datetime]], now: datetime
) -> list[tuple[int, datetime]]:
    """``(vintage_id, valid_at)`` of every ``(vintage_id, issued_at, valid_at)`` row to drop."""
    return [
        (vintage_id, valid_at)
        for vintage_id, issued_at, valid_at in rows
        if not keeps(issued_at, valid_at, now)
    ]
