"""ADR-0009 properties for forecasts.vintages (TASK-0012)."""

from __future__ import annotations

import random
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from hypothesis import given
from hypothesis import strategies as st

from forecasts.vintages import (
    HOUR,
    ForecastHour,
    Vintage,
    daily_summary,
    expand_layer,
    latest,
    nws_vintage,
    parse_duration,
    parse_interval,
    upcoming,
)

ZONE = ZoneInfo("America/Los_Angeles")
BASE = datetime(2026, 12, 25, 12, tzinfo=UTC)
moments = st.integers(min_value=0, max_value=24 * 400).map(lambda h: BASE + h * HOUR)
intervals = st.lists(
    st.tuples(st.integers(min_value=1, max_value=12), st.floats(min_value=0, max_value=50)),
    min_size=1,
    max_size=12,
)


def layer(spans: list[tuple[int, float]]) -> list[dict[str, object]]:
    out, start = [], BASE
    for hours, value in spans:
        out.append({"validTime": f"{start.isoformat()}/PT{hours}H", "value": value})
        start += hours * HOUR
    return out


@given(st.lists(st.tuples(moments, moments), min_size=1, max_size=8))
def test_latest_is_the_max_issued_at_for_any_order(pairs: list[tuple[datetime, datetime]]) -> None:
    vintages = [Vintage("nws", "gridpoint", issued, fetched, ()) for issued, fetched in pairs]
    shuffled = vintages[:]
    random.Random(len(pairs)).shuffle(shuffled)
    best = latest(shuffled)
    assert best is not None
    assert (best.issued_at, best.fetched_at) == max((v.issued_at, v.fetched_at) for v in vintages)
    assert latest([]) is None


@given(intervals)
def test_amounts_keep_their_interval_totals(spans: list[tuple[int, float]]) -> None:
    hourly = expand_layer(layer(spans), "wmoUnit:mm", amount=True)
    assert len(hourly) == sum(h for h, _ in spans)
    assert abs(sum(hourly.values()) - sum(v for _, v in spans)) < 1e-6


@given(intervals)
def test_levels_hold_for_every_hour_of_their_interval(spans: list[tuple[int, float]]) -> None:
    hourly = expand_layer(layer(spans), "wmoUnit:km_h-1", amount=False)
    start = BASE
    for hours, value in spans:
        for n in range(hours):
            assert hourly[start + n * HOUR] == pytest.approx(value / 3.6)
        start += hours * HOUR
    assert sorted(hourly) == [BASE + n * HOUR for n in range(sum(h for h, _ in spans))]


def test_nulls_are_skipped_and_unknown_units_raise() -> None:
    values = [{"validTime": f"{BASE.isoformat()}/PT2H", "value": None}]
    assert expand_layer(values, "wmoUnit:degC", amount=False) == {}
    with pytest.raises(ValueError, match="unsupported NWS unit"):
        expand_layer(values, "wmoUnit:degF", amount=False)


@pytest.mark.parametrize(
    ("text", "expected"),
    [("PT5H", 5), ("PT1H", 1), ("P1D", 24), ("P1DT6H", 30), ("PT30M", 0.5), ("P7DT13H", 181)],
)
def test_durations(text: str, expected: float) -> None:
    assert parse_duration(text) == timedelta(hours=expected)


@pytest.mark.parametrize("text", ["P", "PT", "5H", "PT5S", "P1W", ""])
def test_bad_durations(text: str) -> None:
    with pytest.raises(ValueError, match="duration"):
        parse_duration(text)


def test_intervals() -> None:
    assert parse_interval("2026-12-25T04:00:00-08:00/PT2H") == (BASE, 2)
    assert parse_interval("2026-12-25T12:00:00+00:00/PT30M") == (BASE, 1)
    with pytest.raises(ValueError, match="without a duration"):
        parse_interval("2026-12-25T12:00:00+00:00")
    with pytest.raises(ValueError, match="without an offset"):
        parse_interval("2026-12-25T12:00:00/PT1H")


def test_nws_vintage_merges_layers_on_valid_time() -> None:
    props = {
        "updateTime": "2026-12-25T10:26:52-08:00",
        "temperature": {"uom": "wmoUnit:degC", "values": layer([(2, 5.0)])},
        "windSpeed": {"uom": "wmoUnit:km_h-1", "values": layer([(3, 36.0)])},
    }
    vintage = nws_vintage(props, BASE)
    assert (vintage.source, vintage.model) == ("nws", "gridpoint")
    assert vintage.issued_at == datetime(2026, 12, 25, 18, 26, 52, tzinfo=UTC)
    assert [h.valid_at for h in vintage.hours] == [BASE, BASE + HOUR, BASE + 2 * HOUR]
    assert [h.temperature_c for h in vintage.hours] == [5.0, 5.0, None]
    assert [h.wind_speed_ms for h in vintage.hours] == [10.0, 10.0, 10.0]
    assert vintage.hours[0].dewpoint_c is None


def test_upcoming_keeps_the_current_hour_and_limits() -> None:
    hours = tuple(ForecastHour(BASE + n * HOUR) for n in range(10))
    vintage = Vintage("nws", "gridpoint", BASE, BASE, hours)
    now = BASE + 3 * HOUR + timedelta(minutes=30)
    assert [h.valid_at for h in upcoming(vintage, now, 3)] == [BASE + n * HOUR for n in (3, 4, 5)]
    assert len(upcoming(vintage, BASE, 100)) == 10


@given(st.sampled_from([date(2026, 3, 8), date(2026, 11, 1), date(2026, 12, 25)]))
def test_daily_summary_covers_each_local_day_once(day: date) -> None:
    start = datetime(day.year, day.month, day.day, tzinfo=ZONE).astimezone(UTC) - 6 * HOUR
    hours = [
        ForecastHour(start + n * HOUR, temperature_c=float(n % 17), precip_mm=0.5)
        for n in range(24 * 3)
    ]
    summaries = daily_summary(hours, ZONE)
    days = [s.day for s in summaries]
    assert days == sorted(set(days)) and day in days
    target = next(s for s in summaries if s.day == day)
    local = [h for h in hours if h.valid_at.astimezone(ZONE).date() == day]
    assert len(local) in {23, 24, 25}
    assert target.precip_mm == round(0.5 * len(local), 3)
    assert target.temperature_min_c == min(
        h.temperature_c for h in local if h.temperature_c is not None
    )
    assert target.temperature_max_c == max(
        h.temperature_c for h in local if h.temperature_c is not None
    )


def test_daily_summary_with_missing_values() -> None:
    [summary] = daily_summary(
        [ForecastHour(BASE), ForecastHour(BASE + HOUR, precip_probability_pct=40.0)], ZONE
    )
    assert summary.temperature_min_c is None and summary.temperature_max_c is None
    assert summary.precip_mm is None and summary.precip_probability_max_pct == 40.0
