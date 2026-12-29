"""TASK-0123: moonrise, moonset and astronomical twilight against USNO and invariants."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from almanac.moon_times import moon_altitude, moon_events, moon_position, standard_altitude
from almanac.sky import sky_day
from almanac.sun import elevation, solar_events

USNO = json.loads((Path(__file__).parent / "fixtures" / "usno_sky.json").read_text())
LAT, LON = USNO["latitude"], USNO["longitude"]
LA = ZoneInfo("America/Los_Angeles")
days = st.dates(date(2026, 1, 1), date(2032, 12, 31))


def usno_time(day: str, hhmm: str | None) -> datetime | None:
    if hhmm is None:
        return None
    h, m = map(int, hhmm.split(":"))
    return datetime.fromisoformat(day).replace(hour=h, minute=m, tzinfo=UTC)


@pytest.mark.parametrize("row", USNO["days"], ids=[d["date"] for d in USNO["days"]])
def test_moon_events_match_usno_within_two_minutes(row: dict[str, str | None]) -> None:
    got = moon_events(date.fromisoformat(str(row["date"])), LAT, LON, ZoneInfo("UTC"))
    for name, value in (("moonrise", got.moonrise), ("moonset", got.moonset)):
        expected = usno_time(str(row["date"]), row[name])
        if expected is None:
            assert value is None, f"{name}: USNO has none"
        else:
            assert value is not None
            assert abs((value - expected).total_seconds()) <= 120, f"{name} {value} vs {expected}"


@pytest.mark.parametrize("row", USNO["days"], ids=[d["date"] for d in USNO["days"]])
def test_the_sun_still_matches_usno(row: dict[str, str | None]) -> None:
    """A regression guard for ``solar_events`` with the same vectors."""
    day = date.fromisoformat(str(row["date"]))
    events = [solar_events(day + timedelta(days=k), LAT, LON) for k in (-1, 0)]
    rises = [e.sunrise for e in events if e.sunrise]
    expected = usno_time(str(row["date"]), row["sunrise"])
    assert expected is not None
    assert min(abs((r - expected).total_seconds()) for r in rises) <= 120


@settings(max_examples=60, deadline=None)
@given(days)
def test_astronomical_twilight_is_18_degrees_down_and_outside_civil(day: date) -> None:
    sun = solar_events(day, LAT, LON)
    for at in (sun.astronomical_dawn, sun.astronomical_dusk):
        if at is not None:
            assert abs(elevation(at, LAT, LON) + 18) < 0.3
    if sun.astronomical_dusk and sun.civil_dusk:
        assert sun.astronomical_dusk > sun.civil_dusk
    if sun.astronomical_dawn and sun.civil_dawn:
        assert sun.astronomical_dawn < sun.civil_dawn


def test_a_june_night_at_48_north_may_have_no_astronomical_darkness() -> None:
    # USNO: the sun is lowest near -18.4° on 2027-06-21 at 48.09 N, so darkness is brief
    # or absent; at 49.5 N (a degree north) it never reaches -18°.
    assert solar_events(date(2027, 6, 21), 49.5, LON).astronomical_dusk is None
    assert solar_events(date(2027, 12, 21), LAT, LON).astronomical_dusk is not None


@settings(max_examples=40, deadline=None)
@given(days)
def test_rise_and_set_are_crossings_of_the_standard_altitude(day: date) -> None:
    got = moon_events(day, LAT, LON, LA)
    start = datetime(day.year, day.month, day.day, tzinfo=LA)
    for at, rising in ((got.moonrise, True), (got.moonset, False)):
        if at is None:
            continue
        assert start <= at < start + timedelta(days=1, hours=1)
        before = moon_altitude(at - timedelta(minutes=5), LAT, LON) - standard_altitude(at)
        after = moon_altitude(at + timedelta(minutes=5), LAT, LON) - standard_altitude(at)
        assert (before < 0 < after) if rising else (before > 0 > after)
    # The moon rises or sets at least once in any two days.
    nxt = moon_events(day + timedelta(days=1), LAT, LON, LA)
    assert {got.moonrise, nxt.moonrise} != {None} and {got.moonset, nxt.moonset} != {None}


@settings(max_examples=100, deadline=None)
@given(st.datetimes(datetime(2026, 1, 1), datetime(2032, 12, 31), timezones=st.just(UTC)))
def test_the_moon_is_where_the_moon_can_be(at: datetime) -> None:
    pos = moon_position(at)
    assert -29 < pos.declination < 29  # 23.4° obliquity + 5.1° inclination
    assert 356_000 < pos.distance_km < 407_000
    assert 0 <= pos.right_ascension < 360
    assert -90 <= moon_altitude(at, LAT, LON) <= 90
    # 0.7275 × parallax (54′ at apogee to 61.5′ at perigee) − 0.5667°.
    assert 0.08 < standard_altitude(at) < 0.19


def test_sky_day_publishes_the_new_times() -> None:
    doc = sky_day(date(2027, 1, 15), LA)
    assert doc["moon"]["moonrise"] is not None and doc["moon"]["moonset"] is not None
    assert doc["sun"]["astronomical_dusk"] > doc["sun"]["civil_dusk"]
    assert doc["sun"]["astronomical_dawn"] < doc["sun"]["civil_dawn"]
