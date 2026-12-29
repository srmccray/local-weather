"""Parse SWPC's planetary Kp forecast (TASK-0122, ADR-0036 §1). Pure.

``products/noaa-planetary-k-index-forecast.json`` is a list of 3-hour periods:
``{time_tag, kp, observed, noaa_scale}``. ``time_tag`` is UTC with no offset, ``kp`` is
in thirds (5.67 is "6−") and ``observed`` is ``observed``, ``estimated`` or ``predicted``.
A malformed or out-of-range row is dropped, never raised, so one bad row cannot lose the
forecast.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

KINDS = frozenset({"observed", "estimated", "predicted"})
PERIOD_H = 3
KP_MAX = 9.0


@dataclass(frozen=True)
class KpPeriod:
    start: datetime
    kp: float
    kind: str
    #: NOAA's G scale for the period, e.g. ``G2``; ``None`` below storm level.
    scale: str | None


def _period(row: Any) -> KpPeriod | None:
    if not isinstance(row, dict):
        return None
    tag, kp, kind, scale = (
        row.get("time_tag"),
        row.get("kp"),
        row.get("observed"),
        row.get("noaa_scale"),
    )
    if not isinstance(tag, str) or not isinstance(kind, str) or kind not in KINDS:
        return None
    if isinstance(kp, bool) or not isinstance(kp, int | float) or not 0 <= kp <= KP_MAX:
        return None
    try:
        start = datetime.fromisoformat(tag)
    except ValueError:
        return None
    if start.tzinfo is not None:
        start = start.astimezone(UTC).replace(tzinfo=None)
    if start.minute or start.second or start.microsecond or start.hour % PERIOD_H:
        return None
    return KpPeriod(
        start.replace(tzinfo=UTC),
        round(float(kp), 2),
        str(kind),
        scale if isinstance(scale, str) and scale else None,
    )


def parse_kp_forecast(body: Any) -> list[KpPeriod]:
    """The well-formed periods of ``body``, oldest first, one per start time (the last wins)."""
    if not isinstance(body, list):
        return []
    by_start = {p.start: p for p in map(_period, body) if p is not None}
    return [by_start[k] for k in sorted(by_start)]
