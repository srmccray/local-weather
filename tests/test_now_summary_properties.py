"""ADR-0009 properties for ingestion.now_summary (TASK-0017)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from hypothesis import given
from hypothesis import strategies as st

from ingestion.now_summary import local_midnight, tendency, today, trend
from observations.aggregate import (
    ObservationKey,
    ObservationRecord,
    ObservationValues,
    StoredObservation,
)

ZONE = ZoneInfo("America/Los_Angeles")


def obs(
    at: datetime, temp: float | None = None, slp: float | None = None, precip: float | None = None
) -> StoredObservation:
    key = ObservationKey("nws:K0S9", "K0S9", at)
    values = ObservationValues(
        temperature_c=temp, sea_level_pressure_hpa=slp, precip_last_hour_mm=precip
    )
    return StoredObservation(ObservationRecord(key, values, at), 1)


nows = st.datetimes(
    min_value=datetime(2026, 1, 1), max_value=datetime(2027, 12, 31), timezones=st.just(UTC)
)


@given(nows, st.lists(st.tuples(st.integers(0, 24 * 60), st.floats(-30, 40)), max_size=30))
def test_high_and_low_only_from_after_local_midnight(
    now: datetime, sample: list[tuple[int, float]]
) -> None:
    rows = [obs(now - timedelta(minutes=m), t) for m, t in sample]
    summary = today(rows, now, ZONE)
    start = local_midnight(now, ZONE)
    eligible = [t for m, t in sample if now - timedelta(minutes=m) >= start]
    if not eligible:
        assert summary.high_c is None and summary.low_c is None
    else:
        assert summary.low_c == min(eligible) and summary.high_c == max(eligible)
        assert summary.low_c <= summary.high_c
    assert start.astimezone(ZONE).hour == 0 and start <= now


@given(st.floats(-20, 20, allow_nan=False))
def test_steady_exactly_within_one_hpa(change: float) -> None:
    got = trend(change)
    assert (got == "steady") == (abs(change) <= 1.0)
    assert got in {"steady", "rising", "falling"}
    if got == "rising":
        assert change > 1
    if got == "falling":
        assert change < -1
    assert trend(None) is None


def test_tendency_needs_a_reading_near_three_hours_back() -> None:
    now = datetime(2026, 12, 25, 12, tzinfo=UTC)
    assert tendency([]) is None
    assert tendency([obs(now, slp=1010.0), obs(now - timedelta(hours=1), slp=1011.0)]) is None
    edge = [obs(now, slp=1010.0), obs(now - timedelta(hours=3, minutes=30), slp=1012.0)]
    assert tendency(edge) == -2.0
    late = [obs(now, slp=1010.0), obs(now - timedelta(hours=3, minutes=31), slp=1012.0)]
    assert tendency(late) is None
    nearest = [
        obs(now, slp=1010.0),
        obs(now - timedelta(hours=3, minutes=20), slp=1009.0),
        obs(now - timedelta(hours=3, minutes=5), slp=1008.5),
        obs(now - timedelta(minutes=10)),  # no pressure: ignored
    ]
    assert tendency(nearest) == 1.5
    assert today([], now, ZONE).pressure_trend is None


def test_precip_sums_only_reported_hours_and_dst_midnight() -> None:
    # 2026-03-08 is the spring DST change; local midnight is still 08:00 UTC (PST).
    now = datetime(2026, 3, 8, 20, tzinfo=UTC)
    start = local_midnight(now, ZONE)
    assert start == datetime(2026, 3, 8, 8, tzinfo=UTC)
    rows = [
        obs(start - timedelta(minutes=1), precip=9.0),
        obs(start, precip=0.25),
        obs(start + timedelta(hours=1), precip=None),
        obs(start + timedelta(hours=2), precip=0.5),
        obs(now + timedelta(minutes=5), precip=7.0),
    ]
    assert today(rows, now, ZONE).precip_mm == 0.75
    assert today([obs(start, precip=None)], now, ZONE).precip_mm is None
