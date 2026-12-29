"""Properties of the local-day rollups and the history source rule (TASK-0025)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest
from hypothesis import given
from hypothesis import strategies as st

from almanac.history import DailyNormal, DailyRecord
from almanac.history_days import days_doc
from almanac.rollups import (
    MIN_HOURS,
    Sample,
    day_bounds,
    degree_days,
    hourly,
    hourly_rain,
    local_day,
    local_days,
    pick_station,
    roll_up,
)

ZONE = ZoneInfo("America/Los_Angeles")
BASE = datetime(2027, 3, 13, 8, tzinfo=UTC)
temps = st.one_of(st.none(), st.floats(-20, 40, allow_nan=False))
winds = st.one_of(st.none(), st.floats(0, 40, allow_nan=False))
samples = st.lists(
    st.builds(
        Sample,
        st.integers(0, 60 * 24 * 3).map(lambda m: BASE + timedelta(minutes=m)),
        temps,
        winds,
        winds,
        st.one_of(st.none(), st.floats(0, 20, allow_nan=False)),
    ),
    max_size=120,
)


@given(samples)
def test_high_is_at_least_mean_is_at_least_low(reports: list[Sample]) -> None:
    for day, on_day in local_days(reports, ZONE).items():
        r = roll_up(day, on_day)
        if r.tmean_c is not None:
            assert r.tmax_c is not None and r.tmin_c is not None
            assert r.tmin_c - 0.01 <= r.tmean_c <= r.tmax_c + 0.01
        assert 0 < r.hours <= 25
        assert r.precip_mm is None or r.precip_mm >= 0


@given(samples)
def test_bucketing_keeps_every_report_once(reports: list[Sample]) -> None:
    days = local_days(reports, ZONE)
    assert sum(len(v) for v in days.values()) == len(reports)
    for day, on_day in days.items():
        start, end = day_bounds(day, ZONE)
        assert all(start <= s.time < end and local_day(s.time, ZONE) == day for s in on_day)
        assert [s.time for s in on_day] == sorted(s.time for s in on_day)


@given(samples)
def test_hourly_keeps_the_last_report_per_hour(reports: list[Sample]) -> None:
    hours = hourly(reports)
    keys = [s.time.replace(minute=0, second=0, microsecond=0) for s in hours]
    assert keys == sorted(set(keys))
    assert len(hours) == len({s.time.replace(minute=0, second=0, microsecond=0) for s in reports})
    for s in hours:
        same = [
            r
            for r in reports
            if r.time.replace(minute=0, second=0, microsecond=0)
            == s.time.replace(minute=0, second=0, microsecond=0)
        ]
        assert s.time == max(r.time for r in same)


@given(st.floats(-30, 45, allow_nan=False), st.floats(0, 30, allow_nan=False))
def test_degree_days_are_one_sided(tmin: float, spread: float) -> None:
    hdd, cdd = degree_days(tmin + spread, tmin)
    assert hdd is not None and cdd is not None
    assert hdd >= 0 and cdd >= 0 and (hdd == 0 or cdd == 0)


def test_degree_days_known_values() -> None:
    assert degree_days(None, 2.0) == (None, None)
    assert degree_days(8.0, None) == (None, None)
    assert degree_days(8.0, 2.0) == (24.0, 0.0)  # mean 41 °F
    assert degree_days(30.0, 20.0) == (0.0, 12.0)  # mean 77 °F
    assert degree_days(18.3333, 18.3333) == (0.0, 0.0)


def test_roll_up_values() -> None:
    t = datetime(2026, 12, 24, 20, tzinfo=UTC)
    reports = [
        Sample(t, 5.0, None, 3.0, 0.4),
        Sample(t + timedelta(minutes=20), 9.0, 11.0, 4.0, None),  # a peak between hours
        Sample(t + timedelta(minutes=50), 6.0, None, 2.0, 0.6),
        Sample(t + timedelta(hours=1), 4.0, None, 6.0, 0.0),
    ]
    r = roll_up(date(2026, 12, 24), reports)
    assert (r.tmax_c, r.tmin_c, r.hours) == (9.0, 4.0, 2)
    assert r.tmean_c == 5.0  # the hourly samples: 6.0 and 4.0
    assert r.precip_mm == 0.6
    assert r.gust_ms == 11.0
    calm = roll_up(date(2026, 12, 24), [Sample(t, None, None, 3.5, None)])
    assert (calm.gust_ms, calm.tmax_c, calm.tmean_c, calm.precip_mm) == (3.5, None, None, None)
    assert roll_up(date(2026, 12, 24), []).hours == 0


def full_day(day: date, every: int = 60) -> list[Sample]:
    start, end = day_bounds(day, ZONE)
    out, t = [], start
    while t < end:
        out.append(Sample(t.astimezone(UTC), 5.0))
        t += timedelta(minutes=every)
    return out


@pytest.mark.parametrize(
    ("day", "hours"), [(date(2027, 3, 14), 23), (date(2027, 11, 7), 25), (date(2027, 6, 1), 24)]
)
def test_dst_days(day: date, hours: int) -> None:
    assert roll_up(day, full_day(day, 30)).hours == hours
    start, end = day_bounds(day, ZONE)
    assert (end - start) == timedelta(hours=hours)


def test_pick_station_prefers_airports_with_enough_hours() -> None:
    day = date(2026, 12, 24)
    full = full_day(day)
    few = full[: MIN_HOURS - 1]
    assert pick_station({"K0S9": full, "KNUW": full}) == "K0S9"
    assert pick_station({"K0S9": few, "KNUW": full, "KPAE": full}) == "KNUW"
    assert pick_station({"K0S9": few, "KNUW": few[:3], "KPAE": full[:MIN_HOURS]}) == "KPAE"
    assert pick_station({"K0S9": few[:2], "KNUW": few[:5]}) == "KNUW"
    assert pick_station({"KNUW": few[:5], "K0S9": few[:5]}) == "K0S9"  # a tie keeps preference
    assert pick_station({"C1035": few[:3], "KPAE": few[:3]}) == "KPAE"
    assert pick_station({"C1035": few[:3]}) == "C1035"
    assert pick_station({"K0S9": [], "KNUW": []}) is None
    assert pick_station({}) is None


def record(source: str, day: date, **values: float) -> DailyRecord:
    kind = "modelled" if source == "era5" else "observed"
    return DailyRecord(source, source.upper(), day, kind, **values)  # type: ignore[arg-type]


def test_source_rule() -> None:
    d = date(2026, 12, 20)
    rows = [
        record("era5", d, tmax_c=9.0, tmin_c=3.0, precip_mm=2.0, wind_max_ms=10.0),
        record(
            "nws-observed", d, tmax_c=10.0, tmin_c=4.0, precip_mm=1.0, wind_max_ms=15.0, tmean_c=7.0
        ),
        record("cocorahs-greenbank", d, precip_mm=3.3),
        record("era5", d + timedelta(days=1), tmax_c=8.0, tmin_c=2.0, precip_mm=None),
        record("acis-coupeville", d + timedelta(days=1), precip_mm=5.0),
        record("nws-observed", d + timedelta(days=2), tmax_c=None, tmin_c=None, precip_mm=0.0),
        record("acis-coupeville", d + timedelta(days=2), tmax_c=6.0, tmin_c=1.0),
    ]
    normal = DailyNormal("USC00451783", 12, 20, 8.0, 2.0, 5.5)
    days = days_doc(d, d + timedelta(days=3), rows, {(12, 20): normal})
    first, second, third, fourth = days
    assert (first["tmax_c"], first["tmean_c"], first["gust_ms"]) == (10.0, 7.0, 15.0)
    assert first["sources"]["temperature"]["source"] == "nws-observed"
    assert (first["precip_mm"], first["sources"]["precip"]["source"]) == (3.3, "cocorahs-greenbank")
    assert first["anomaly_c"] == 2.0 and first["normal_precip_mm"] == 5.5
    assert second["sources"]["temperature"]["kind"] == "modelled"
    assert (second["precip_mm"], second["sources"]["precip"]["source"]) == (5.0, "acis-coupeville")
    assert second["normal_tmax_c"] is None and second["anomaly_c"] is None
    assert third["sources"]["temperature"]["source"] == "acis-coupeville"
    assert (third["precip_mm"], third["sources"]["precip"]["source"]) == (0.0, "nws-observed")
    assert fourth["sources"] == {"temperature": None, "precip": None}
    assert (fourth["hdd"], fourth["cdd"]) == (None, None)
    assert days_doc(d, d - timedelta(days=1), rows, {}) == []


def test_bounds_and_buckets_use_the_given_zone_not_the_machine() -> None:
    tokyo = ZoneInfo("Asia/Tokyo")
    start, end = day_bounds(date(2026, 12, 25), tokyo)
    assert (start, end) == (
        datetime(2026, 12, 24, 15, tzinfo=UTC),
        datetime(2026, 12, 25, 15, tzinfo=UTC),
    )
    assert start.utcoffset() == timedelta(0) and end.utcoffset() == timedelta(0)
    late = Sample(datetime(2026, 12, 24, 16, tzinfo=UTC), 1.0)
    assert local_day(late.time, tokyo) == date(2026, 12, 25)
    assert list(local_days([late], tokyo)) == [date(2026, 12, 25)]
    assert list(local_days([late], ZONE)) == [date(2026, 12, 24)]


def test_hourly_ignores_seconds() -> None:
    t = datetime(2026, 12, 24, 20, 59, 30, tzinfo=UTC)
    assert len(hourly([Sample(t, 1.0), Sample(t.replace(second=45), 2.0)])) == 1
    assert hourly([Sample(t, 1.0), Sample(t.replace(second=45), 2.0)])[0].temperature_c == 2.0


@given(samples)
def test_hourly_rain_is_each_hours_largest_report(reports: list[Sample]) -> None:
    """TASK-0117: a reported hour's rain is its largest report; unreported hours are absent."""
    got = hourly_rain(reports)
    by_hour: dict[datetime, list[float]] = {}
    for s in reports:
        if s.precip_mm is not None:
            hour = s.time.replace(minute=0, second=0, microsecond=0)
            by_hour.setdefault(hour, []).append(s.precip_mm)
    assert got == {h: max(v) for h, v in by_hour.items()}


def test_the_routine_report_wins_over_a_later_five_minute_report() -> None:
    t = datetime(2026, 12, 24, 20, tzinfo=UTC)
    reports = [
        Sample(t + timedelta(minutes=20), 6.0, None, None, 0.5),  # a SPECI
        Sample(t + timedelta(minutes=53), 6.0, None, None, 1.3),  # the routine METAR
        Sample(t + timedelta(minutes=55), 6.0, None, None, None),  # a five-minute report
    ]
    assert hourly_rain(reports) == {t: 1.3}
    assert roll_up(date(2026, 12, 24), reports).precip_mm == 1.3


def test_hourly_rain_keys_by_whole_utc_hour() -> None:
    pacific = timezone(timedelta(hours=-8))
    late = datetime(2026, 12, 24, 12, 59, 30, 500, tzinfo=pacific)
    assert hourly_rain([Sample(late, None, None, None, 0.4)]) == {
        datetime(2026, 12, 24, 20, tzinfo=UTC): 0.4
    }
