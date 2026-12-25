"""Pure observation aggregate (ADR-0018, ADR-0022).

A record is keyed by ``(source, station, observed_at)``. Resolution is a
commutative "greatest wins" merge: the record with the latest ``fetched_at``
(ties broken by a canonical value ordering) is kept, so batch order never
changes the final stored values. ``revision`` counts value changes for a key.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, fields
from datetime import datetime
from enum import StrEnum
from typing import Any


@dataclass(frozen=True, order=True)
class ObservationKey:
    source: str
    station: str
    observed_at: datetime


@dataclass(frozen=True)
class ObservationValues:
    """SI values (ADR-0022). ``None`` means missing, never zero."""

    temperature_c: float | None = None
    dewpoint_c: float | None = None
    humidity_pct: float | None = None
    wind_speed_ms: float | None = None
    wind_gust_ms: float | None = None
    wind_dir_deg: float | None = None
    pressure_hpa: float | None = None
    sea_level_pressure_hpa: float | None = None
    visibility_m: float | None = None
    precip_last_hour_mm: float | None = None
    description: str | None = None
    qc: tuple[tuple[str, str], ...] = ()


VALUE_FIELDS = tuple(
    f.name for f in fields(ObservationValues) if f.name not in {"description", "qc"}
)


def present(value: Any) -> tuple[Any, ...]:
    """``None`` sorts before every present value (``None`` is only ever compared to ``None``)."""
    return (value is not None, value)


def sort_key(values: ObservationValues) -> tuple[Any, ...]:
    """Total order over values, used only to break ``fetched_at`` ties deterministically."""
    numbers = tuple(present(getattr(values, name)) for name in VALUE_FIELDS)
    return (*numbers, present(values.description), tuple(sorted(values.qc)))


@dataclass(frozen=True)
class ObservationRecord:
    key: ObservationKey
    values: ObservationValues
    fetched_at: datetime


@dataclass(frozen=True)
class StoredObservation:
    record: ObservationRecord
    revision: int


class Change(StrEnum):
    INSERTED = "inserted"
    UPDATED = "updated"
    TOUCHED = "touched"
    UNCHANGED = "unchanged"


def precedence(record: ObservationRecord) -> tuple[Any, ...]:
    return (record.fetched_at, sort_key(record.values))


def resolve(
    existing: StoredObservation | None, incoming: ObservationRecord
) -> tuple[StoredObservation, Change]:
    if existing is None:
        return StoredObservation(incoming, 1), Change.INSERTED
    if precedence(incoming) <= precedence(existing.record):
        return existing, Change.UNCHANGED
    if incoming.values == existing.record.values:
        return StoredObservation(incoming, existing.revision), Change.TOUCHED
    return StoredObservation(incoming, existing.revision + 1), Change.UPDATED


@dataclass(frozen=True)
class IngestPlan:
    """Rows to write. ``touched`` rows only refresh ``fetched_at``."""

    inserts: dict[ObservationKey, StoredObservation] = field(default_factory=dict)
    updates: dict[ObservationKey, StoredObservation] = field(default_factory=dict)
    touched: int = 0

    @property
    def inserted(self) -> int:
        return len(self.inserts)

    @property
    def updated(self) -> int:
        return len(self.updates) - self.touched


def plan_ingest(
    existing: Mapping[ObservationKey, StoredObservation], batch: Iterable[ObservationRecord]
) -> IngestPlan:
    current = dict(existing)
    for record in batch:
        current[record.key] = resolve(current.get(record.key), record)[0]
    inserts = {k: v for k, v in current.items() if k not in existing}
    updates = {k: v for k, v in current.items() if k in existing and v != existing[k]}
    touched = sum(1 for k, v in updates.items() if v.revision == existing[k].revision)
    return IngestPlan(inserts, updates, touched)
