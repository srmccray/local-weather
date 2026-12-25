"""ADR-0009 properties for almanac.sun and almanac.moon (TASK-0022)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from almanac.moon import NAMES, SYNODIC_DAYS, next_phases, phase
from almanac.sun import day_length_change_s, elevation, solar_events, solar_noon, sun_position
from core.location import TOWN_LAT, TOWN_LON

days = st.dates(min_value=date(1950, 1, 1), max_value=date(2100, 12, 31))
moments = st.datetimes(
    min_value=datetime(1950, 1, 1), max_value=datetime(2100, 1, 1), timezones=st.just(UTC)
)


@given(days)
def test_events_are_ordered_and_golden_hours_nest(day: date) -> None:
    s = solar_events(day, TOWN_LAT, TOWN_LON)
    assert s.civil_dawn and s.sunrise and s.sunset and s.civil_dusk
    assert s.golden_morning and s.golden_evening
    assert s.civil_dawn < s.golden_morning[0] < s.sunrise < s.golden_morning[1] < s.solar_noon
    assert s.solar_noon < s.golden_evening[0] < s.sunset < s.golden_evening[1] < s.civil_dusk
    assert s.day_length_s == round((s.sunset - s.sunrise).total_seconds())
    # The local solar day: noon falls on the asked date in UTC.
    assert s.solar_noon.date() == day


@given(days)
def test_events_sit_at_their_elevations(day: date) -> None:
    s = solar_events(day, TOWN_LAT, TOWN_LON)
    assert s.sunrise and s.civil_dusk and s.golden_morning
    assert elevation(s.sunrise, TOWN_LAT, TOWN_LON) == pytest.approx(-0.833, abs=0.05)
    assert elevation(s.civil_dusk, TOWN_LAT, TOWN_LON) == pytest.approx(-6.0, abs=0.05)
    assert elevation(s.golden_morning[1], TOWN_LAT, TOWN_LON) == pytest.approx(6.0, abs=0.05)
    noon = elevation(solar_noon(day, TOWN_LON), TOWN_LAT, TOWN_LON)
    assert noon > elevation(s.solar_noon + timedelta(minutes=20), TOWN_LAT, TOWN_LON)
    assert noon > elevation(s.solar_noon - timedelta(minutes=20), TOWN_LAT, TOWN_LON)


@given(days)
def test_day_length_changes_by_under_five_minutes(day: date) -> None:
    change = day_length_change_s(day, TOWN_LAT, TOWN_LON)
    assert change is not None and abs(change) < 5 * 60
    # Lengthening between the winter and summer solstices, shortening otherwise.
    if (3, 1) <= (day.month, day.day) <= (6, 10):
        assert change > 0
    if (9, 1) <= (day.month, day.day) <= (12, 10):
        assert change < 0


def test_polar_day_and_night_are_total() -> None:
    night = solar_events(date(2026, 12, 21), 80.0, 15.0)
    assert night.sunrise is None and night.sunset is None and night.day_length_s is None
    assert night.golden_morning is None and day_length_change_s(date(2026, 12, 21), 80, 15) is None
    day = solar_events(date(2026, 6, 21), 80.0, 15.0)
    assert day.sunrise is None and day.civil_dusk is None


@given(moments)
def test_phase_is_bounded_and_named(at: datetime) -> None:
    p = phase(at)
    assert 0.0 <= p.illumination <= 1.0
    assert 0.0 <= p.age_days < SYNODIC_DAYS
    assert p.name in NAMES


@given(moments)
def test_next_phases_are_future_and_in_cycle_order(at: datetime) -> None:
    nxt = next_phases(at)
    assert all(when > at for when in nxt.values())
    assert all(when - at <= timedelta(days=29.9) for when in nxt.values())
    order = ["new", "first_quarter", "full", "last_quarter"]
    ranked = sorted(order, key=lambda name: nxt[name])
    start = order.index(ranked[0])
    assert ranked == order[start:] + order[:start]
    # At a new moon the disc is dark; at a full moon it is lit.
    assert phase(nxt["new"]).illumination < 0.01 and phase(nxt["new"]).name == "New Moon"
    assert phase(nxt["full"]).illumination > 0.99 and phase(nxt["full"]).name == "Full Moon"
    assert phase(nxt["first_quarter"]).name == "First Quarter"
    assert phase(nxt["last_quarter"]).name == "Last Quarter"
    assert phase(nxt["first_quarter"]).illumination == pytest.approx(0.5, abs=0.03)


# Published oracles (Meeus, Astronomical Algorithms 2nd ed.; USNO). TD = UT + ΔT; the
# module subtracts a fixed 69 s, so a TD oracle is compared with the result plus 69 s.
DELTA_T = timedelta(seconds=69)


def test_sun_position_matches_meeus_examples() -> None:
    # Examples 25.a and 28.b: 1992-10-13 0h TD.
    declination, eq_time = sun_position(datetime(1992, 10, 13, tzinfo=UTC) - DELTA_T)
    assert declination == pytest.approx(-7.78507, abs=0.005)
    assert eq_time == pytest.approx(13.7101, abs=0.02)
    # A June solstice: declination is the obliquity, and the equation of time is small.
    june, june_eq = sun_position(datetime(2026, 6, 21, 8, 24, tzinfo=UTC))
    assert june == pytest.approx(23.436, abs=0.01)
    assert abs(june_eq) < 2.5


def test_phase_matches_meeus_example() -> None:
    # Example 48.a: 1992-04-12 0h TD, illuminated fraction 0.6786.
    p = phase(datetime(1992, 4, 12, tzinfo=UTC) - DELTA_T)
    assert p.illumination == pytest.approx(0.6786, abs=0.003)
    assert p.name == "Waxing Gibbous" and 8 < p.age_days < 11


@pytest.mark.parametrize(
    ("after", "name", "published", "tolerance_s"),
    [
        # Example 49.a: new moon 1977-02-18 03:37:42 TD (all terms; ours omits A1-A14).
        (datetime(1977, 2, 15), "new", datetime(1977, 2, 18, 3, 37, 42), 120),
        # Example 49.b: last quarter 2044-01-21 23:48:17 TD.
        (datetime(2044, 1, 15), "last_quarter", datetime(2044, 1, 21, 23, 48, 17), 60),
    ],
)
def test_phases_match_meeus_examples(
    after: datetime, name: str, published: datetime, tolerance_s: int
) -> None:
    got = next_phases(after.replace(tzinfo=UTC))[name] + DELTA_T
    assert abs(got - published.replace(tzinfo=UTC)) <= timedelta(seconds=tolerance_s)


def test_phases_match_usno_january_2024() -> None:
    usno = {  # UTC, to the minute
        "last_quarter": datetime(2024, 1, 4, 3, 30, tzinfo=UTC),
        "new": datetime(2024, 1, 11, 11, 57, tzinfo=UTC),
        "first_quarter": datetime(2024, 1, 18, 3, 53, tzinfo=UTC),
        "full": datetime(2024, 1, 25, 17, 54, tzinfo=UTC),
    }
    got = next_phases(datetime(2024, 1, 1, tzinfo=UTC))
    for name, at in usno.items():
        assert abs(got[name] - at) <= timedelta(seconds=60), name


# Independent oracles: the `astral` 3.2 library (computed once; not a dependency), for
# the event on the UTC date it falls on. The two agree within 35 s at these latitudes.
ASTRAL = [
    (
        48.09,
        -122.58,
        date(2026, 3, 20),
        "2026-03-20T14:13:01",
        "2026-03-21T02:23:09",
        "2026-03-21T02:54:49",
    ),
    (
        48.09,
        -122.58,
        date(2026, 9, 5),
        "2026-09-05T13:34:14",
        "2026-09-06T02:42:39",
        "2026-09-06T03:15:04",
    ),
    (
        48.09,
        -122.58,
        date(2027, 1, 30),
        "2027-01-30T15:41:06",
        "2027-01-31T01:06:41",
        "2027-01-31T01:40:54",
    ),
    (
        21.31,
        -157.86,
        date(2026, 3, 20),
        "2026-03-20T16:35:22",
        "2026-03-21T04:42:24",
        "2026-03-21T05:05:02",
    ),
    (
        21.31,
        -157.86,
        date(2026, 9, 5),
        "2026-09-05T16:16:16",
        "2026-09-06T04:43:25",
        "2026-09-06T05:06:15",
    ),
    (
        21.31,
        -157.86,
        date(2027, 1, 30),
        "2027-01-30T17:09:32",
        "2027-01-31T04:20:11",
        "2027-01-31T04:43:53",
    ),
    (
        64.84,
        -147.72,
        date(2026, 3, 20),
        "2026-03-20T15:50:39",
        "2026-03-21T04:07:25",
        "2026-03-21T04:57:38",
    ),
    (
        64.84,
        -147.72,
        date(2026, 9, 5),
        "2026-09-05T14:44:16",
        "2026-09-06T04:52:39",
        "2026-09-06T05:46:30",
    ),
    (
        64.84,
        -147.72,
        date(2027, 1, 30),
        "2027-01-30T18:43:19",
        "2027-01-31T01:25:58",
        "2027-01-31T02:27:20",
    ),
    (
        -33.87,
        151.21,
        date(2026, 3, 20),
        "2026-03-19T19:58:09",
        "2026-03-20T08:06:43",
        "2026-03-20T08:32:06",
    ),
    (
        -33.87,
        151.21,
        date(2026, 9, 5),
        "2026-09-04T20:09:00",
        "2026-09-05T07:39:30",
        "2026-09-05T08:05:01",
    ),
    (
        -33.87,
        151.21,
        date(2027, 1, 30),
        "2027-01-29T19:14:18",
        "2027-01-30T09:01:53",
        "2027-01-30T09:29:38",
    ),
]


@pytest.mark.parametrize(("lat", "lon", "day", "rise", "set_", "dusk"), ASTRAL)
def test_sun_events_match_an_independent_implementation(
    lat: float, lon: float, day: date, rise: str, set_: str, dusk: str
) -> None:
    s = solar_events(day, lat, lon)
    for got, want in ((s.sunrise, rise), (s.sunset, set_), (s.civil_dusk, dusk)):
        assert got is not None
        expected = datetime.fromisoformat(want).replace(tzinfo=UTC)
        assert abs(got - expected) <= timedelta(seconds=60), (lat, day, want)
