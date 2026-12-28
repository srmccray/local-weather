"""TASK-0075 invariants for the explorer's run coverage (analytics.coverage)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from hypothesis import given
from hypothesis import strategies as st

from analytics.coverage import JITTER, MAX_DAYS, Run, check_range, coverage, floor_hour

T0 = datetime(2026, 12, 1, tzinfo=UTC)
H = timedelta(hours=1)
statuses = st.sampled_from(["succeeded", "failed"])
runs = st.lists(
    st.tuples(st.sampled_from(["a", "b", "replay"]), st.integers(-200, 48 * 60), statuses),
    max_size=80,
).map(lambda rs: [Run(p, T0 + timedelta(minutes=m), s) for p, m, s in rs])
CADENCES = {"a": H, "b": 3 * H}


@given(runs)
def test_counts_conserve_the_ledger(rs) -> None:
    end = T0 + 48 * H
    got = {p.provider: p for p in coverage(rs, CADENCES, T0, end)}
    for provider in {"a", "b"} | {r.provider for r in rs}:
        inside = [r for r in rs if r.provider == provider and T0 <= r.started_at < end]
        cells = got[provider].hours
        assert sum(sum(c.counts.values()) for c in cells) == len(inside)
        for c in cells:
            assert c.t == floor_hour(c.t) and T0 <= c.t < end
            assert c.counts == {
                s: n
                for s in {"succeeded", "failed"}
                if (
                    n := sum(1 for r in inside if floor_hour(r.started_at) == c.t and r.status == s)
                )
            }
            # A missed hour never has a run in it, and late runs are runs.
            assert not (c.missed and c.counts)
            assert c.late <= sum(c.counts.values())
        assert [c.t for c in cells] == sorted({c.t for c in cells})
    assert ("replay" in got) == any(r.provider == "replay" for r in rs)
    if "replay" in got:
        assert got["replay"].cadence_h is None
        assert not any(c.missed or c.late for c in got["replay"].hours)


@given(st.integers(1, 6), st.integers(0, 47), st.integers(1, 12))
def test_one_skipped_slot_is_one_miss(cadence_h, skip, every) -> None:
    cadence = cadence_h * H
    slots = [T0 - cadence + k * cadence + timedelta(minutes=2) for k in range(60 // cadence_h)]
    skipped = slots[min(skip // cadence_h + 1, len(slots) - 2)]
    end = T0 + 48 * H
    rs = [Run("a", t, "succeeded") for t in slots if t != skipped and t < end]
    [a] = coverage(rs, {"a": cadence}, T0, end)
    missed = [c.t for c in a.hours if c.missed]
    if T0 <= skipped < end:
        assert missed == [floor_hour(skipped + JITTER)]
    late = [c.t for c in a.hours if c.late]
    after = skipped + cadence
    assert late == ([floor_hour(after)] if T0 <= after < end else [])


def test_no_runs_no_marks_and_limits() -> None:
    [a] = coverage([], {"a": H}, T0, T0 + 24 * H)
    assert (a.provider, a.cadence_h, a.hours) == ("a", 1.0, ())
    assert check_range(T0, T0 + timedelta(days=MAX_DAYS)) is None
    assert check_range(T0, T0 + timedelta(days=MAX_DAYS, seconds=1)) == (
        "coverage ranges are at most 31 days"
    )
    assert check_range(T0, T0) == "to must be after from"
    # The range start is floored to the hour; a run in the first partial hour still counts.
    [b] = coverage(
        [Run("b", T0 + timedelta(minutes=5), "failed")], {}, T0 + timedelta(minutes=30), T0 + H
    )
    assert b.hours[0].counts == {"failed": 1} and b.cadence_h is None


def test_a_long_outage_misses_every_slot() -> None:
    rs = [Run("a", T0 - H + timedelta(minutes=2), "succeeded")]
    [a] = coverage(rs, {"a": H}, T0, T0 + 5 * H)
    assert [c.t for c in a.hours if c.missed] == [T0 + i * H for i in range(5)]
    [b] = coverage(rs + [Run("a", T0 + 4 * H, "succeeded")], {"a": H}, T0, T0 + 5 * H)
    assert [c.t for c in b.hours if c.missed] == [T0 + i * H for i in range(4)]
    assert [(c.t, c.late) for c in b.hours if c.late] == [(T0 + 4 * H, 1)]


def test_late_is_strictly_past_half_a_cadence() -> None:
    at_edge = [Run("a", T0, "succeeded"), Run("a", T0 + 90 * timedelta(minutes=1), "failed")]
    [a] = coverage(at_edge, {"a": H}, T0, T0 + 3 * H)
    assert [c.late for c in a.hours if c.counts] == [0, 0]
    past = [Run("a", T0, "succeeded"), Run("a", T0 + 91 * timedelta(minutes=1), "failed")]
    [b] = coverage(past, {"a": H}, T0, T0 + 3 * H)
    assert [(c.t, c.late) for c in b.hours if c.late] == [(T0 + H, 1)]
