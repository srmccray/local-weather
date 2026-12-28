"""TASK-0078 invariants for the explorer's wind rose (analytics.wind_rose)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from hypothesis import given
from hypothesis import strategies as st

from analytics.wind_rose import BINS, SECTORS, hourly, rose, sector, speed_bin

T0 = datetime(2026, 12, 1, tzinfo=UTC)
reports = st.lists(
    st.tuples(
        st.integers(0, 48 * 60),
        st.one_of(st.none(), st.floats(0, 40, allow_nan=False)),
        st.one_of(st.none(), st.floats(0, 360, allow_nan=False, exclude_max=True)),
    ),
    max_size=120,
).map(lambda rs: [(T0 + timedelta(minutes=m), s, d) for m, s, d in rs])


@given(reports)
def test_every_hour_lands_once(rs) -> None:
    r = rose(rs)
    hours = {t.replace(minute=0) for t, s, _ in rs if s is not None}
    assert r.hours == len(hours)
    assert r.calm + r.variable + sum(map(sum, r.counts)) == r.hours
    assert len(r.counts) == len(SECTORS) and all(len(c) == len(BINS) for c in r.counts)


@given(st.floats(0, 360, allow_nan=False, exclude_max=True), st.integers(1, 15))
def test_sectors_rotate_with_the_wind(deg, k) -> None:
    turned = (deg + 22.5 * k) % 360
    if abs((deg + 11.25) % 22.5) > 1e-6 and abs((deg + 11.25) % 22.5 - 22.5) > 1e-6:
        assert sector(turned) == (sector(deg) + k) % 16


def test_sector_edges_by_hand() -> None:
    assert [sector(d) for d in (0, 11.24, 348.75, 359.99, 360, 720)] == [0, 0, 0, 0, 0, 0]
    assert sector(11.25) == 1 and sector(202.5) == SECTORS.index("SSW")
    assert sector(-22.5) == SECTORS.index("NNW")
    assert [speed_bin(s) for s in (0.5, 3.99, 4.0, 7.99, 8.0, 12.99, 13.0, 40)] == [
        0, 0, 1, 1, 2, 2, 3, 3,
    ]  # fmt: skip


def test_hours_are_vector_means() -> None:
    # 350° and 10° average to north, not to 180°; speeds average as scalars.
    rows = [
        (T0, 4.0, 350.0),
        (T0 + timedelta(minutes=6), 6.0, 10.0),
        (T0 + timedelta(hours=1), None, 90.0),
    ]
    [(speed, direction)] = hourly(rows)
    assert speed == 5.0 and direction is not None
    assert min(direction, 360 - direction) < 3
    r = rose(rows)
    assert (r.hours, r.calm, r.variable, r.counts[0]) == (1, 0, 0, (0, 1, 0, 0))
    # Wind with no direction is variable; a still hour is calm whatever the vane says.
    v = rose(
        [
            (T0, 3.0, None),
            (T0 + timedelta(hours=1), 0.2, 180.0),
            (T0 + timedelta(hours=2), 0.0, None),
        ]
    )
    assert (v.hours, v.calm, v.variable) == (3, 2, 1)
    assert rose([]) == rose([(T0, None, 10.0)])
    assert hourly([(T0, 0.0, 90.0)]) == [(0.0, None)]


def test_edges_of_calm_hours_and_directions() -> None:
    at = T0 + timedelta(minutes=30, seconds=15, microseconds=5)
    r = rose([(at, 0.5, 270.0), (at + timedelta(seconds=20), 0.5, 270.0)])
    assert (r.hours, r.calm) == (1, 0)
    assert r.counts[SECTORS.index("W")] == (1, 0, 0, 0)
    assert hourly([(at, 0.8, 100.0)])[0][1] is not None
    [(_, east)] = hourly([(T0, 5.0, 90.0), (T0 + timedelta(minutes=1), 5.0, 90.0)])
    assert east is not None and abs(east - 90) < 1e-9
    [(_, se)] = hourly([(T0, 5.0, 135.0)])
    assert se is not None and abs(se - 135) < 1e-9
    assert sector(359.7) == 0 and sector(360.4) == 0
