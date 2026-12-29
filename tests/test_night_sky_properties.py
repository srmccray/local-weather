"""TASK-0124: invariants of tonight's window, the aurora watch and the moon-up spans."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from hypothesis import given, settings
from hypothesis import strategies as st

from almanac.moon_times import moon_altitude, moon_up_spans, standard_altitude
from almanac.night_sky import (
    AURORA_KP,
    CLEAR_PCT,
    HIGH_KP,
    HOUR,
    PERIOD,
    THIN_MOON,
    Night,
    aurora,
    dark_hours,
    night_for,
    stargazing,
    tonight,
)

LAT, LON = 48.09, -122.58
ZONE = ZoneInfo("America/Los_Angeles")
BASE = datetime(2027, 1, 8, 2, tzinfo=UTC)

minutes = st.integers(0, 59)


@st.composite
def nights(draw: st.DrawFn) -> Night:
    dusk = BASE + timedelta(minutes=draw(st.integers(0, 120)), seconds=draw(st.integers(0, 59)))
    return Night(dusk, dusk + timedelta(minutes=draw(st.integers(30, 14 * 60))))


@st.composite
def spans(draw: st.DrawFn, night: Night) -> list[tuple[datetime, datetime]]:
    cuts = sorted(draw(st.lists(st.integers(-60, 15 * 60), max_size=6, unique=True)))
    pairs = list(zip(cuts[::2], cuts[1::2], strict=False))
    return [
        (night.dusk + timedelta(minutes=a), night.dusk + timedelta(minutes=b)) for a, b in pairs
    ]


def overlaps(a: tuple[datetime, datetime], b: tuple[datetime, datetime]) -> bool:
    return a[0] < b[1] and b[0] < a[1]


def is_dark(hour: datetime, night: Night, up: list[tuple[datetime, datetime]], lit: float) -> bool:
    inside = night.dusk <= hour and hour + HOUR <= night.dawn and hour.minute == 0
    return inside and (lit < THIN_MOON or not any(overlaps((hour, hour + HOUR), s) for s in up))


@settings(max_examples=300)
@given(st.data())
def test_dark_hours_are_exactly_the_whole_dark_hours_of_the_night(data: st.DataObject) -> None:
    night = data.draw(nights())
    up = data.draw(spans(night))
    lit = data.draw(st.floats(0, 1))
    dark = dark_hours(night, up, lit)
    candidates = [BASE + timedelta(hours=k) for k in range(-1, 18)]
    assert dark == [h for h in candidates if is_dark(h, night, up, lit)]


@settings(max_examples=300)
@given(st.data())
def test_the_window_is_the_longest_dark_clear_run_and_the_earliest_of_equals(
    data: st.DataObject,
) -> None:
    night = data.draw(nights())
    up = data.draw(spans(night))
    lit = data.draw(st.floats(0, 1))
    dark = dark_hours(night, up, lit)
    cover = {h: data.draw(st.none() | st.floats(0, 100)) for h in dark}
    window = stargazing(night, dark, cover, up, lit)

    def good(h: datetime) -> bool:
        sky = cover.get(h)
        return h in dark and sky is not None and sky < CLEAR_PCT

    runs: list[tuple[datetime, datetime]] = []
    for h in sorted(dark):
        if good(h):
            if runs and runs[-1][1] == h:
                runs[-1] = (runs[-1][0], h + HOUR)
            else:
                runs.append((h, h + HOUR))
    if not runs:
        assert window is None
        return
    assert window is not None
    longest = max(r[1] - r[0] for r in runs)
    assert window.end - window.start == longest >= HOUR
    assert (window.start, window.end) == next(r for r in runs if r[1] - r[0] == longest)
    assert night.dusk <= window.start and window.end <= night.dawn
    assert window.moon in {"sets", "rises", "down", "thin"}
    if window.moon == "sets":
        assert window.moon_at is not None and night.dusk < window.moon_at <= window.start
    if window.moon == "rises":
        assert window.moon_at is not None and window.end <= window.moon_at < night.dawn
    if window.moon in {"down", "thin"}:
        assert window.moon_at is None


@settings(max_examples=300)
@given(st.data())
def test_aurora_is_null_exactly_when_no_overlapping_period_reaches_the_threshold(
    data: st.DataObject,
) -> None:
    night = data.draw(nights())
    periods = [
        (BASE + timedelta(hours=3 * k - 6), round(t / 3, 2))
        for k, t in enumerate(data.draw(st.lists(st.integers(0, 27), max_size=8)))
    ]
    watch = aurora(night, periods)
    active = [
        (s, kp)
        for s, kp in periods
        if kp >= AURORA_KP and overlaps((s, s + PERIOD), (night.dusk, night.dawn))
    ]
    assert (watch is None) == (not active)
    if watch is not None:
        assert watch.kp_max == max(kp for _, kp in active)
        assert watch.high == (watch.kp_max >= HIGH_KP)
        assert night.dusk <= watch.start < watch.end <= night.dawn
        assert watch.start == max(night.dusk, min(s for s, _ in active))


def test_the_threshold_edges() -> None:
    night = Night(BASE, BASE + timedelta(hours=12))
    assert aurora(night, [(BASE, 5.66)]) is None
    at = aurora(night, [(BASE, 5.67)])
    assert at is not None and not at.high
    high = aurora(night, [(BASE, 7.67)])
    assert high is not None and high.high
    # A period ending exactly at dusk, or starting exactly at dawn, does not overlap.
    assert aurora(night, [(BASE - PERIOD, 9.0), (night.dawn, 9.0)]) is None


@settings(max_examples=25, deadline=None)
@given(st.integers(0, 6 * 365))
def test_moon_up_spans_are_ordered_inside_and_true(offset: int) -> None:
    start = datetime(2026, 1, 1, 2, tzinfo=UTC) + timedelta(days=offset)
    end = start + timedelta(hours=14)
    up = moon_up_spans(start, end, LAT, LON)
    flat = [t for span in up for t in span]
    assert flat == sorted(flat) and all(start <= t <= end for t in flat)
    for a, b in up:
        mid = a + (b - a) / 2
        assert moon_altitude(mid, LAT, LON) > standard_altitude(mid) - 0.05
    for (_, b), (a, _) in zip(up, up[1:], strict=False):
        mid = b + (a - b) / 2
        assert moon_altitude(mid, LAT, LON) < standard_altitude(mid)


@settings(max_examples=40, deadline=None)
@given(st.integers(0, 6 * 365), st.integers(0, 23))
def test_the_night_is_in_progress_or_next(offset: int, hour: int) -> None:
    now = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(days=offset, hours=hour)
    night = night_for(now, ZONE, LAT, LON)
    if night is not None:
        assert night.dusk < night.dawn
        assert now < night.dawn
        assert night.dawn - now < timedelta(days=1, hours=12)


@settings(max_examples=300)
@given(st.data())
def test_the_moon_note_follows_the_rule(data: st.DataObject) -> None:
    """Thin when a faint moon is up; else the latest moonset before the window; else the
    first moonrise after it; else down."""
    night = data.draw(nights())
    up = data.draw(spans(night))
    lit = data.draw(st.floats(0, 1))
    dark = dark_hours(night, up, lit)
    window = stargazing(night, dark, dict.fromkeys(dark, 0.0), up, lit)
    if window is None:
        return
    span = (window.start, window.end)
    sets = [b for _, b in up if night.dusk < b <= window.start]
    rises = [a for a, _ in up if window.end <= a < night.dawn]
    if lit < THIN_MOON and any(overlaps(span, s) for s in up):
        assert (window.moon, window.moon_at) == ("thin", None)
    elif sets:
        assert (window.moon, window.moon_at) == ("sets", max(sets))
    elif rises:
        assert (window.moon, window.moon_at) == ("rises", min(rises))
    else:
        assert (window.moon, window.moon_at) == ("down", None)


def test_a_moon_up_at_dusk_opens_the_first_span() -> None:
    # 2027-01-22 is the full moon: it is up all evening.
    start = datetime(2027, 1, 22, 6, tzinfo=UTC)
    up = moon_up_spans(start, start + timedelta(hours=4), LAT, LON)
    assert up == [(start, start + timedelta(hours=4))]


def test_a_half_moon_setting_after_midnight_bounds_the_window() -> None:
    now = datetime(2027, 1, 15, 20, tzinfo=UTC)  # noon local; 46 % lit, sets about 1:42 AM
    cover = {datetime(2027, 1, 15, tzinfo=UTC) + timedelta(hours=k): 10.0 for k in range(48)}
    window = tonight(now, ZONE, LAT, LON, cover, [])["stargazing"]
    assert window["moon_note"]["kind"] == "sets"
    moonset = datetime.fromisoformat(window["moon_note"]["at"])
    assert moonset.microsecond == 0
    assert datetime.fromisoformat(window["start"]) - moonset < HOUR
    assert window["end"] == datetime(2027, 1, 16, 14, tzinfo=UTC).isoformat()  # 6 AM local


def test_hours_already_past_are_not_offered() -> None:
    now = datetime(2027, 1, 8, 9, 30, tzinfo=UTC)  # 1:30 AM local, new moon
    cover = {datetime(2027, 1, 8, tzinfo=UTC) + timedelta(hours=k): 10.0 for k in range(24)}
    window = tonight(now, ZONE, LAT, LON, cover, [])["stargazing"]
    assert window["start"] == datetime(2027, 1, 8, 9, tzinfo=UTC).isoformat()  # the 1 AM hour
