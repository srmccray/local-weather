"""ADR-0009 properties for forecasts.retention (TASK-0034)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from forecasts.retention import (
    VERIFICATION_LEADS,
    WINDOW,
    cutoff,
    keeps,
    lead_hours,
    rows_to_prune,
)

NOW = datetime(2026, 12, 25, 12, tzinfo=UTC)
issues = st.integers(min_value=0, max_value=60 * 24 * 60).map(lambda m: NOW - timedelta(minutes=m))
leads = st.integers(min_value=-2 * 60, max_value=200 * 60).map(lambda m: timedelta(minutes=m))
row_sets = st.lists(
    st.tuples(st.integers(min_value=1, max_value=50), issues, leads), max_size=60
).map(lambda rows: [(vid, issued, issued + lead) for vid, issued, lead in rows])


def survivors(
    rows: list[tuple[int, datetime, datetime]], now: datetime
) -> list[tuple[int, datetime, datetime]]:
    doomed = set(rows_to_prune(rows, now))
    return [r for r in rows if (r[0], r[2]) not in doomed]


@given(row_sets)
def test_pruning_is_idempotent_and_spares_the_window(
    rows: list[tuple[int, datetime, datetime]],
) -> None:
    kept = survivors(rows, NOW)
    assert rows_to_prune(kept, NOW) == []
    inside = [r for r in rows if r[1] >= NOW - WINDOW]
    assert all(r in kept for r in inside)


@given(row_sets)
def test_every_kept_old_row_is_at_a_verification_lead(
    rows: list[tuple[int, datetime, datetime]],
) -> None:
    for _, issued_at, valid_at in survivors(rows, NOW):
        if issued_at < NOW - WINDOW:
            assert lead_hours(issued_at, valid_at) in VERIFICATION_LEADS


@pytest.mark.parametrize(
    ("minutes", "hours"),
    [
        (0, 0),
        (29, 0),
        (30, 1),
        (31, 1),
        (6 * 60 - 31, 5),
        (6 * 60 - 30, 6),
        (6 * 60 + 29, 6),
        (-30, 0),
        (-31, -1),
    ],
)
def test_lead_rounds_half_hours_up(minutes: int, hours: int) -> None:
    assert lead_hours(NOW, NOW + timedelta(minutes=minutes)) == hours


def test_window_boundary_and_leads() -> None:
    assert cutoff(NOW) == NOW - timedelta(days=30)
    edge = NOW - timedelta(days=30)
    assert keeps(edge, edge + timedelta(hours=5), NOW)
    older = edge - timedelta(seconds=1)
    assert not keeps(older, older + timedelta(hours=5), NOW)
    assert sorted(VERIFICATION_LEADS) == [6, 12, 24, 48, 72, 120, 168]
    for lead in range(0, 200):
        assert keeps(older, older + timedelta(hours=lead), NOW) == (lead in VERIFICATION_LEADS)
    with pytest.raises(ValueError, match="timezone-aware"):
        cutoff(datetime(2026, 12, 25))
