"""Hypothesis invariants for the collection policy (TASK-0011, ADR-0009)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from hypothesis import given
from hypothesis import strategies as st

from ingestion.scheduler_policy import (
    FRESH_FOR,
    JITTER,
    SOURCES,
    catch_up_due,
    due,
    freshness,
)

moments = st.datetimes(
    min_value=datetime(2000, 1, 1), max_value=datetime(2100, 1, 1), timezones=st.just(UTC)
)
gaps = st.timedeltas(min_value=timedelta(0), max_value=timedelta(days=30))
cadences = st.timedeltas(min_value=timedelta(minutes=15), max_value=timedelta(days=2))


@given(moments, gaps, cadences)
def test_due_iff_cadence_minus_jitter_elapsed(
    last: datetime, gap: timedelta, cadence: timedelta
) -> None:
    assert due(last, last + gap, cadence) is (gap >= cadence - JITTER)


@given(moments, cadences)
def test_never_run_is_always_due(now: datetime, cadence: timedelta) -> None:
    assert due(None, now, cadence)


@given(moments, gaps)
def test_freshness_boundary(newest: datetime, gap: timedelta) -> None:
    assert freshness(newest, newest + gap) == ("fresh" if gap < FRESH_FOR else "stale")


@given(moments)
def test_no_data_is_never(now: datetime) -> None:
    assert freshness(None, now) == "never"


@given(moments, cadences)
def test_due_is_unaffected_by_the_caller_timezone(last: datetime, cadence: timedelta) -> None:
    pacific = ZoneInfo("America/Los_Angeles")
    later = last + cadence  # absolute arithmetic in UTC, then shown in Pacific time
    assert due(last.astimezone(pacific), later, cadence)
    assert due(last, later.astimezone(pacific), cadence)
    assert not due(last.astimezone(pacific), later - JITTER - timedelta(seconds=1), cadence)


def test_naive_times_are_rejected() -> None:
    naive = datetime(2026, 12, 25, 5, 0)
    with pytest.raises(ValueError, match="timezone-aware"):
        due(naive, naive.replace(tzinfo=UTC), timedelta(hours=1))
    with pytest.raises(ValueError, match="timezone-aware"):
        freshness(naive, naive.replace(tzinfo=UTC))


def test_hourly_observations_and_forecast_are_registered() -> None:
    assert [(s.name, s.cadence, s.fresh_for) for s in SOURCES] == [
        ("nws-observations", timedelta(hours=1), timedelta(hours=3)),
        ("nws-forecast", timedelta(hours=1), timedelta(hours=6)),
        ("open-meteo", timedelta(hours=3), timedelta(hours=9)),
        ("nws-alerts", timedelta(hours=1), timedelta(hours=3)),
        ("coops-tides", timedelta(hours=24), timedelta(hours=36)),
        ("coops-water-level", timedelta(hours=1), timedelta(hours=3)),
        ("open-meteo-air", timedelta(hours=1), timedelta(hours=3)),
        ("airnow", timedelta(hours=1), timedelta(hours=3)),
        ("nws-marine", timedelta(hours=3), timedelta(hours=9)),
        ("open-meteo-marine", timedelta(hours=3), timedelta(hours=9)),
        ("swpc-kp", timedelta(hours=3), timedelta(hours=9)),
    ]


def test_naive_now_is_rejected_too() -> None:
    aware = datetime(2026, 12, 25, 5, 0, tzinfo=UTC)
    with pytest.raises(ValueError, match="timezone-aware"):
        due(aware, aware.replace(tzinfo=None), timedelta(hours=1))
    with pytest.raises(ValueError, match="timezone-aware"):
        freshness(aware, aware.replace(tzinfo=None))


def test_exact_boundaries() -> None:
    last = datetime(2026, 12, 25, 5, 0, tzinfo=UTC)
    hour = timedelta(hours=1)
    assert due(last, last + hour - JITTER, hour)
    assert not due(last, last + hour - JITTER - timedelta(microseconds=1), hour)
    assert freshness(last, last + FRESH_FOR) == "stale"
    assert freshness(last, last + FRESH_FOR - timedelta(microseconds=1)) == "fresh"


statuses = st.sampled_from([None, "succeeded", "failed"])


@given(statuses, moments, gaps, cadences)
def test_catch_up_runs_only_a_due_source_whose_newest_run_failed(
    newest: str | None, last: datetime, gap: timedelta, cadence: timedelta
) -> None:
    """TASK-0109: the catch-up is the hourly rule narrowed to sources that just failed."""
    now = last + gap
    assert catch_up_due(newest, last, now, cadence) is (
        newest == "failed" and due(last, now, cadence)
    )
    assert catch_up_due(newest, None, now, cadence) is (newest == "failed")


@given(st.sampled_from([s for s in SOURCES if s.cadence == timedelta(hours=1)]), moments)
def test_a_source_caught_up_at_five_past_is_due_at_the_next_hour(
    source: object, at: datetime
) -> None:
    """55 minutes after a :05 success clears ``cadence - JITTER`` for every hourly source."""
    cadence = source.cadence  # type: ignore[attr-defined]
    assert due(at, at + timedelta(minutes=55), cadence)
