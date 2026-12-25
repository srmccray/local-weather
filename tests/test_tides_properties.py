"""ADR-0009 properties for almanac.tides (TASK-0014)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from hypothesis import given
from hypothesis import strategies as st

from almanac.tides import (
    TideEvent,
    alternating,
    join_levels,
    parse_extremes,
    parse_series,
    snapshot,
    upcoming,
)

BASE = datetime(2026, 12, 25, tzinfo=UTC)
minutes = st.integers(min_value=0, max_value=60 * 24 * 10)
events = st.lists(
    st.builds(
        TideEvent,
        minutes.map(lambda m: BASE + timedelta(minutes=m)),
        st.floats(min_value=-2, max_value=5, allow_nan=False),
        st.sampled_from(["high", "low"]),
    ),
    max_size=30,
)


@given(events)
def test_alternating_orders_alternates_and_keeps_input(sample: list[TideEvent]) -> None:
    out = alternating(sample)
    assert [e.time for e in out] == sorted(e.time for e in out)
    assert len({e.time for e in out}) == len(out)
    assert all(a.kind != b.kind for a, b in zip(out, out[1:], strict=False))
    assert set(out) <= set(sample)


def test_a_double_high_keeps_the_higher_and_a_double_low_the_lower() -> None:
    t = [BASE + timedelta(hours=h) for h in range(4)]
    out = alternating(
        [
            TideEvent(t[0], 3.0, "high"),
            TideEvent(t[1], 3.4, "high"),
            TideEvent(t[2], -0.5, "low"),
            TideEvent(t[3], -0.2, "low"),
        ]
    )
    assert out == [TideEvent(t[1], 3.4, "high"), TideEvent(t[2], -0.5, "low")]
    first = alternating([TideEvent(t[0], 3.4, "high"), TideEvent(t[1], 3.0, "high")])
    assert first == [TideEvent(t[0], 3.4, "high")]
    low = alternating([TideEvent(t[0], -0.5, "low"), TideEvent(t[1], -0.2, "low")])
    assert low == [TideEvent(t[0], -0.5, "low")]


series = st.dictionaries(
    minutes.map(lambda m: BASE + timedelta(minutes=6 * (m // 6))),
    st.floats(min_value=-2, max_value=5, allow_nan=False),
    max_size=40,
)


@given(series, series)
def test_join_pairs_equal_times_and_surge_is_the_difference(
    observed: dict[datetime, float], predicted: dict[datetime, float]
) -> None:
    joined = join_levels(observed, predicted)
    assert [w.time for w in joined] == sorted(observed.keys() & predicted.keys())
    for w in joined:
        assert w.observed_m == observed[w.time] and w.predicted_m == predicted[w.time]
        assert abs(w.surge_m - (w.observed_m - w.predicted_m)) < 1e-3


@given(events, minutes, st.integers(min_value=1, max_value=30))
def test_upcoming_is_exactly_the_window(sample: list[TideEvent], m: int, days: int) -> None:
    now = BASE + timedelta(minutes=m)
    got = upcoming(sample, now, days)
    assert got == [e for e in sample if now <= e.time < now + timedelta(days=days)]


def test_parsing_skips_blank_heights_and_unknown_types() -> None:
    payload = {
        "predictions": [
            {"t": "2026-12-25 07:05", "v": "-1.264", "type": "L"},
            {"t": "2026-12-25 10:00", "v": "", "type": "H"},
            {"t": "2026-12-25 12:00", "v": "1.0", "type": "X"},
            {"t": "2026-12-25 14:43", "v": "4.16", "type": "h"},
        ]
    }
    assert parse_extremes(payload) == [
        TideEvent(datetime(2026, 12, 25, 7, 5, tzinfo=UTC), -1.264, "low"),
        TideEvent(datetime(2026, 12, 25, 14, 43, tzinfo=UTC), 4.16, "high"),
    ]
    levels = {"data": [{"t": "2026-12-25 19:36", "v": "2.673"}, {"t": "2026-12-25 19:42", "v": ""}]}
    assert parse_series(levels, "data") == {datetime(2026, 12, 25, 19, 36, tzinfo=UTC): 2.673}
    assert parse_series({}, "data") == {} and parse_extremes({}) == []


def test_snapshot_keeps_the_last_day_of_levels_and_the_newest_as_latest() -> None:
    now = BASE + timedelta(days=2)
    observed = {now - timedelta(hours=h): 1.0 + h for h in (0, 12, 24, 25)}
    predicted = dict.fromkeys(observed, 1.0)
    snap = snapshot("A", [], "B", join_levels(observed, predicted), now, 1)
    assert [w.time for w in snap.series] == sorted(now - timedelta(hours=h) for h in (0, 12, 24))
    assert snap.latest is not None and snap.latest.time == now and snap.latest.surge_m == 0.0
    assert snapshot("A", [], "B", [], now, 1).latest is None


def test_ties_boundaries_and_duplicates() -> None:
    t = [BASE + timedelta(hours=h) for h in range(4)]
    # A tie keeps the earlier extreme; a lower second low replaces the first.
    assert alternating([TideEvent(t[0], 3.0, "high"), TideEvent(t[1], 3.0, "high")]) == [
        TideEvent(t[0], 3.0, "high")
    ]
    assert alternating([TideEvent(t[0], -0.2, "low"), TideEvent(t[1], -0.5, "low")]) == [
        TideEvent(t[1], -0.5, "low")
    ]
    assert alternating([TideEvent(t[0], -0.2, "low"), TideEvent(t[1], -0.2, "low")]) == [
        TideEvent(t[0], -0.2, "low")
    ]
    # A repeated timestamp is skipped, and later events still follow it.
    repeated = [
        TideEvent(t[0], 3.0, "high"),
        TideEvent(t[0], -1.0, "low"),
        TideEvent(t[1], -1.0, "low"),
    ]
    assert alternating(repeated) == [TideEvent(t[0], 3.0, "high"), TideEvent(t[1], -1.0, "low")]
    # The window is half-open: an event exactly ``days`` ahead is excluded.
    edge = TideEvent(BASE + timedelta(days=1), 1.0, "high")
    assert upcoming([edge], BASE, 1) == [] and upcoming([edge], BASE, 2) == [edge]
    snap = snapshot("9447883", [edge], "9444900", [], BASE, 2)
    assert (snap.station, snap.extremes, snap.level_station) == ("9447883", (edge,), "9444900")
