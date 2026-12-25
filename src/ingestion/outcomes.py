"""Per-source result of one collector run (TASK-0011)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SourceOutcome:
    source: str
    status: str  # ok | partial | failed | skipped
    inserted: int = 0
    updated: int = 0
    failed_stations: tuple[str, ...] = ()
    error: str | None = None
