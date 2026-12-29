"""When a provider's failures deserve a message (TASK-0110, ADR-0033 §5).

Pure. The collector hands over a provider's newest ledger rows, newest first, and gets
back the message to send, if any: one at the third failure in a row, and one at the first
success after three or more. Retries and the :05 catch-up absorb the rest.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

#: Failures in a row that raise an alarm.
THRESHOLD = 3
#: Ledger rows the decision needs: the newest, and the run of failures behind it.
ALARM_WINDOW = THRESHOLD + 1


@dataclass(frozen=True)
class LedgerRow:
    status: str
    error_class: str | None = None
    http_status: int | None = None


def consecutive_failures(rows: Sequence[LedgerRow]) -> int:
    """Failed rows before the newest success, counting from the newest row."""
    count = 0
    for row in rows:
        if row.status != "failed":
            break
        count += 1
    return count


def alarm_for(provider: str, rows: Sequence[LedgerRow]) -> str | None:
    """The message for a provider after a run, or None.

    Fires at exactly ``THRESHOLD`` failures in a row, so a long outage sends one message,
    and once more on the first success after it."""
    if not rows:
        return None
    newest = rows[0]
    if newest.status == "failed":
        if consecutive_failures(rows) != THRESHOLD:
            return None
        detail = newest.error_class or "unknown"
        if newest.http_status is not None:
            detail = f"{detail}, {newest.http_status}"
        return f"{provider} failed {THRESHOLD} runs in a row ({detail})"
    if consecutive_failures(rows[1:]) >= THRESHOLD:
        return f"{provider} recovered"
    return None
