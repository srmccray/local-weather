"""The retry policy (TASK-0107, ADR-0033 §1, §2). Pure: no I/O and no HTTP client.

Waits of about 2 s and 8 s with ±25 % jitter, ``Retry-After`` up to 20 s, the ledger's
error classes for an HTTP status, and the run budget that every retry in one collector run
shares. ``providers/retry.py`` applies it to ``httpx`` requests.
"""

from __future__ import annotations

import asyncio
import random
import time
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from dataclasses import dataclass, field
from email.utils import parsedate_to_datetime
from typing import Literal

ErrorClass = Literal["transient", "rate_limited", "client", "parse", "unknown"]

RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})
#: Waits before the first and second retry, in seconds, before jitter.
BASE_WAITS = (2.0, 8.0)
JITTER = 0.25
RETRY_AFTER_CAP_S = 20.0
#: The run's deadline: past it no retry starts a wait (90 s Lambda, 30 s left to publish).
BUDGET_S = 60.0

Sleep = Callable[[float], Awaitable[None]]


def backoff(attempt: int, rand: float) -> float:
    """The wait before retry ``attempt`` (1 or 2): its base, scaled by ``rand`` in [0, 1)
    to within ±25 %."""
    base = BASE_WAITS[min(max(attempt, 1), len(BASE_WAITS)) - 1]
    return base * (1 - JITTER + 2 * JITTER * min(max(rand, 0.0), 1.0))


def retry_after(header: str | None, now: float) -> float | None:
    """Seconds to wait from a ``Retry-After`` header (seconds or an HTTP date), or ``None``
    when it is absent, unreadable or longer than the cap."""
    if not header:
        return None
    text = header.strip()
    try:
        wait = float(text)
    except ValueError:
        try:
            wait = parsedate_to_datetime(text).timestamp() - now
        except (TypeError, ValueError, IndexError, OverflowError):
            return None
    if wait != wait or wait > RETRY_AFTER_CAP_S:  # NaN, or too long to wait for
        return None
    return max(wait, 0.0)


def classify_status(status: int) -> ErrorClass:
    """The ledger class of a failed HTTP answer."""
    if status == 429:
        return "rate_limited"
    if 500 <= status <= 599:
        return "transient"
    if 400 <= status <= 499:
        return "client"
    return "unknown"


async def _real_sleep(seconds: float) -> None:
    await asyncio.sleep(seconds)


async def _no_sleep(_seconds: float) -> None:
    return None


@dataclass
class RunBudget:
    """One deadline for every retry in a run, with the sleep, clock and randomness used."""

    deadline: float
    sleep: Sleep = _real_sleep
    clock: Callable[[], float] = time.monotonic
    rand: Callable[[], float] = random.random
    #: Each request's attempts and its last status, in order (TASK-0108 reads them).
    requests: list[tuple[int, int | None]] = field(default_factory=list)

    @classmethod
    def starting_now(cls, *, fixtures: bool = False, seconds: float = BUDGET_S) -> RunBudget:
        """A budget from now. Against recorded fixtures nothing is gained by waiting."""
        return cls(time.monotonic() + seconds, sleep=_no_sleep if fixtures else _real_sleep)

    def allows(self, wait: float) -> bool:
        return self.clock() + wait <= self.deadline

    def mark(self) -> int:
        return len(self.requests)

    def since(self, mark: int) -> tuple[int, int | None]:
        """The most attempts any request made since ``mark``, and the last status seen."""
        made = self.requests[mark:]
        if not made:
            return 1, None
        statuses = [s for _, s in made if s is not None]
        return max(a for a, _ in made), (statuses[-1] if statuses else None)


#: The current run's budget, set by the collector; adapters built outside a run make their own.
current_budget: ContextVar[RunBudget | None] = ContextVar("current_budget", default=None)
