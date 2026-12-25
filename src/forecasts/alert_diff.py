"""What changed between the published alert set and the current one (TASK-0033)."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class AlertDiff:
    added: tuple[str, ...]
    removed: tuple[str, ...]

    @property
    def empty(self) -> bool:
        return not self.added and not self.removed


def diff(published: Iterable[str], current: Iterable[str]) -> AlertDiff:
    """Ids that appeared and ids that left, each sorted."""
    before, after = set(published), set(current)
    return AlertDiff(tuple(sorted(after - before)), tuple(sorted(before - after)))


def changed(published_digest: str | None, current_digest: str) -> bool:
    """A missing published digest (first poll, no alerts.json yet) always counts as changed."""
    return published_digest != current_digest
