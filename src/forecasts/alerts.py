"""NWS alerts as a pure domain (TASK-0013): what is active, in what order, and its digest.

The NWS active feed is the source of truth. An alert is active while it is in the
latest fetch, unless another message in that fetch updates or cancels it, it is itself
a cancellation, or its end has passed.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

#: NWS significance, read from the event name: a banner orders by this before severity
#: (a Special Weather Statement is often CAP "Moderate" while an Advisory is "Minor").
SIGNIFICANCE: tuple[str, ...] = ("Warning", "Watch", "Advisory")
SEVERITY: tuple[str, ...] = ("Extreme", "Severe", "Moderate", "Minor")
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


@dataclass(frozen=True)
class AlertRecord:
    id: str
    event: str
    status: str
    message_type: str
    severity: str
    urgency: str
    certainty: str
    headline: str | None
    description: str | None
    instruction: str | None
    area: str
    zones: tuple[str, ...]
    references: tuple[str, ...]
    sent: datetime | None
    effective: datetime | None
    onset: datetime | None
    expires: datetime | None
    ends: datetime | None
    first_seen_at: datetime | None = None
    last_seen_at: datetime | None = None


def significance_rank(event: str) -> int:
    for rank, word in enumerate(SIGNIFICANCE):
        if event.endswith(word):
            return rank
    return len(SIGNIFICANCE)


def severity_rank(severity: str) -> int:
    return SEVERITY.index(severity) if severity in SEVERITY else len(SEVERITY)


def order_key(alert: AlertRecord) -> tuple[int, int, int, datetime, float, str]:
    onset = alert.onset or EPOCH
    sent = (alert.sent or EPOCH).timestamp()
    return (
        significance_rank(alert.event),
        severity_rank(alert.severity),
        alert.onset is None,
        onset,
        -sent,
        alert.id,
    )


def ordered(alerts: Iterable[AlertRecord]) -> list[AlertRecord]:
    """Warnings, then watches, advisories and statements; then severity, onset, newest sent."""
    return sorted(alerts, key=order_key)


def ends_at(alert: AlertRecord) -> datetime | None:
    return alert.ends or alert.expires


def active(
    alerts: Iterable[AlertRecord], latest_fetch: datetime | None, now: datetime
) -> list[AlertRecord]:
    """The active set in display order; empty before the first fetch."""
    if latest_fetch is None:
        return []
    current = [a for a in alerts if a.last_seen_at == latest_fetch]
    replaced = {ref for a in current for ref in a.references}
    keep = [
        a
        for a in current
        if a.status == "Actual"
        and a.message_type != "Cancel"
        and a.id not in replaced
        and ((end := ends_at(a)) is None or end > now)
    ]
    return ordered(keep)


def digest(alerts: Sequence[AlertRecord]) -> str:
    """SHA-256 of the sorted ``(id, sent, message_type)``: order-independent."""
    rows = sorted(
        [a.id, a.sent.astimezone(UTC).isoformat() if a.sent else "", a.message_type] for a in alerts
    )
    return hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()
