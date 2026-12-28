"""TASK-0075 invariants for the explorer's M4 buckets (analytics.series)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from hypothesis import given
from hypothesis import strategies as st

from analytics.series import (
    DAILY_VARIABLES,
    MAX_BUCKETS,
    MAX_OBSERVATION_DAYS,
    OBSERVATION_VARIABLES,
    bucket,
    check_range,
    column,
    index,
    is_daily,
    series,
)

T0 = datetime(2026, 12, 1, tzinfo=UTC)
SPAN = timedelta(days=3)
offsets = st.integers(0, int(SPAN.total_seconds()))
values = st.floats(-60, 60, allow_nan=False)
rows = st.lists(st.tuples(offsets, values), max_size=200, unique_by=lambda r: r[0]).map(
    lambda rs: [(T0 + timedelta(seconds=s), v) for s, v in rs]
)


@given(rows, st.integers(1, 50))
def test_bucketing_is_a_partition_with_m4_extremes(rs, n) -> None:
    end = T0 + SPAN
    got = bucket(rs, T0, end, n)
    assert sum(b.n for b in got) == len(rs)
    assert [b.t for b in got] == sorted({b.t for b in got})
    width = SPAN / n
    for b in got:
        i = round((b.t - T0) / width)
        assert b.t == T0 + width * i
        inside = sorted(r for r in rs if index(r[0], T0, end, n) == i)
        vs = [v for _, v in inside]
        assert (b.min, b.max, b.n) == (min(vs), max(vs), len(vs))
        assert (b.first, b.last) == (inside[0][1], inside[-1][1])
        assert b.min <= b.mean <= b.max or abs(b.mean - b.min) < 1e-3 or abs(b.mean - b.max) < 1e-3
        assert b.min <= b.first <= b.max and b.min <= b.last <= b.max


@given(offsets, st.integers(1, MAX_BUCKETS))
def test_index_is_in_range_and_monotonic(s, n) -> None:
    end = T0 + SPAN
    t = T0 + timedelta(seconds=s)
    i = index(t, T0, end, n)
    assert 0 <= i < n
    assert index(T0, T0, end, n) == 0 and index(end, T0, end, n) == n - 1
    assert index(t + timedelta(seconds=1), T0, end, n) >= i or t + timedelta(seconds=1) > end


@given(rows, st.integers(1, 300))
def test_series_is_points_or_buckets_never_both(rs, n) -> None:
    rs = rs + [(T0 - timedelta(hours=1), 1.0), (T0 + timedelta(hours=1), None)]
    s = series("KPAE", rs, T0, T0 + SPAN, n)
    kept = sorted((t, v) for t, v in rs if v is not None and T0 <= t <= T0 + SPAN)
    assert s.station == "KPAE" and s.n == len(kept)
    if len(kept) <= n:
        assert s.buckets is None and [(p.t, p.v) for p in s.points] == kept
    else:
        assert s.points is None and sum(b.n for b in s.buckets) == len(kept)
        assert len(s.buckets) <= n


def test_limits_and_the_allow_list() -> None:
    day = timedelta(days=1)
    assert check_range("temperature_c", T0, T0 + day, 300) is None
    assert check_range("temperature_c", T0, T0 + day * MAX_OBSERVATION_DAYS, MAX_BUCKETS) is None
    assert check_range("temperature_c", T0, T0 + day * 401, 300) == (
        "observation ranges are at most 400 days"
    )
    assert check_range("daily.tmax_c", T0 - day * 40_000, T0, 1) is None
    assert check_range("temperature_c", T0, T0 + day, 0) == "buckets must be 1 to 1000"
    assert check_range("temperature_c", T0, T0 + day, 1001) == "buckets must be 1 to 1000"
    assert check_range("temperature_c", T0, T0, 10) == "to must be after from"
    assert check_range("observed_at", T0, T0 + day, 10) == "unknown variable 'observed_at'"
    assert column("daily.precip_mm") == "precip_mm" and column("wind_gust_ms") == "wind_gust_ms"
    assert is_daily("daily.tmin_c") and not is_daily("temperature_c")
    assert not set(OBSERVATION_VARIABLES) & set(DAILY_VARIABLES)
    for bad in ("description", "qc", "source", "latitude"):
        try:
            column(bad)
        except KeyError:
            continue
        raise AssertionError(bad)


def test_a_bucket_by_hand() -> None:
    rs = [(T0 + timedelta(hours=h), v) for h, v in [(0, 3.0), (1, 1.0), (2, 2.0), (30, 9.0)]]
    a, b = bucket(rs, T0, T0 + timedelta(hours=48), 2)
    assert (a.t, a.min, a.max, a.mean, a.first, a.last, a.n) == (T0, 1.0, 3.0, 2.0, 3.0, 2.0, 3)
    assert (b.t, b.n, b.mean) == (T0 + timedelta(hours=24), 1, 9.0)
    assert bucket(rs, T0 + timedelta(minutes=30), T0 + timedelta(hours=2), 3)[0].first == 1.0
    assert bucket([(T0, 1.23456)], T0, T0 + timedelta(hours=1), 1)[0].mean == 1.2346
