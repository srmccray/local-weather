"""Backfill planning (TASK-0016): what each source still needs, in bounded chunks. Pure."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class Span:
    """A source's whole history; ``end`` may move forward with ``today``."""

    source: str
    start: date
    end: date


def chunks(start: date, end: date, years: int) -> Iterator[tuple[date, date]]:
    """Consecutive, non-overlapping ``[a, b]`` chunks of at most ``years`` calendar years.

    Chunks after the first begin on 1 January, so a rerun lines up with earlier runs.
    """
    if years < 1:
        raise ValueError("chunk size must be at least one year")
    cursor = start
    while cursor <= end:
        stop = min(end, date(cursor.year + years, 1, 1) - timedelta(days=1))
        yield cursor, stop
        cursor = stop + timedelta(days=1)


def remaining(
    span: Span, completed_through: date | None, until: date | None = None
) -> tuple[date, date] | None:
    """The range still to load: after ``completed_through``, up to ``until`` and the span end."""
    start = (
        span.start
        if completed_through is None
        else max(span.start, completed_through + timedelta(days=1))
    )
    end = span.end if until is None else min(span.end, until)
    return (start, end) if start <= end else None
