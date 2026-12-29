"""Run coverage for the Data Explorer (TASK-0075, ADR-0028): provider by hour.

Pure. Each hour cell counts the ledger runs that started in it, by status (a success that
needed a retry counts as ``recovered``, TASK-0108), plus:

- ``late``: runs that started more than half a cadence after they were due, where "due" is
  one cadence after the provider's previous run.
- ``missed``: a due moment (the previous run plus a whole number of cadences, plus the
  scheduler's jitter) fell inside the hour and no run started in it.

Providers without a known cadence (replays, backfills) get counts only, never ``missed``.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta

HOUR = timedelta(hours=1)
MAX_DAYS = 31
#: The scheduler fires within a few minutes of the hour (``ingestion.scheduler_policy``).
JITTER = timedelta(minutes=10)


@dataclass(frozen=True)
class Run:
    provider: str
    started_at: datetime
    status: str
    #: Requests retried within the run (TASK-0108): a success after a retry is "recovered".
    attempts: int = 1

    @property
    def shown_as(self) -> str:
        return "recovered" if self.status == "succeeded" and self.attempts > 1 else self.status


@dataclass
class Cell:
    t: datetime
    counts: dict[str, int] = field(default_factory=dict)
    late: int = 0
    missed: bool = False


@dataclass(frozen=True)
class ProviderCoverage:
    provider: str
    cadence_h: float | None
    #: Only hours with a run or a miss, in time order.
    hours: tuple[Cell, ...]


def floor_hour(t: datetime) -> datetime:
    return t.replace(minute=0, second=0, microsecond=0)


def check_range(start: datetime, end: datetime) -> str | None:
    if end <= start:
        return "to must be after from"
    if end - start > timedelta(days=MAX_DAYS):
        return f"coverage ranges are at most {MAX_DAYS} days"
    return None


def _misses(
    starts: list[datetime], cadence: timedelta, start: datetime, end: datetime
) -> set[datetime]:
    """Hours in ``[start, end)`` holding a due moment with no run started in that hour."""
    ran = {floor_hour(s) for s in starts}
    out: set[datetime] = set()
    previous = [s for s in starts if s < start]
    anchors = ([previous[-1]] if previous else []) + [s for s in starts if s >= start]
    for i, anchor in enumerate(anchors):
        stop = anchors[i + 1] if i + 1 < len(anchors) else end
        due = anchor + cadence + JITTER
        while due < stop and due < end:
            hour = floor_hour(due)
            if hour >= start and hour not in ran:
                out.add(hour)
            due += cadence
    return out


def coverage(
    runs: Iterable[Run],
    cadences: Mapping[str, timedelta],
    start: datetime,
    end: datetime,
) -> tuple[ProviderCoverage, ...]:
    """Every provider seen in ``runs`` or in ``cadences``, by name.

    ``runs`` may include runs before ``start``; they only anchor the first due moment.
    """
    start = floor_hour(start)
    by_provider: dict[str, list[Run]] = {name: [] for name in cadences}
    for run in runs:
        by_provider.setdefault(run.provider, []).append(run)
    out = []
    for provider in sorted(by_provider):
        ordered = sorted(by_provider[provider], key=lambda r: r.started_at)
        cadence = cadences.get(provider)
        cells: dict[datetime, Cell] = {}
        for i, run in enumerate(ordered):
            if not start <= run.started_at < end:
                continue
            hour = floor_hour(run.started_at)
            cell = cells.setdefault(hour, Cell(hour))
            cell.counts[run.shown_as] = cell.counts.get(run.shown_as, 0) + 1
            gap = run.started_at - ordered[i - 1].started_at if i > 0 else None
            if cadence is not None and gap is not None and gap > cadence * 1.5:
                cell.late += 1
        if cadence is not None:
            for hour in _misses([r.started_at for r in ordered], cadence, start, end):
                cells.setdefault(hour, Cell(hour)).missed = True
        out.append(
            ProviderCoverage(
                provider,
                None if cadence is None else cadence / HOUR,
                tuple(cells[h] for h in sorted(cells)),
            )
        )
    return tuple(out)
