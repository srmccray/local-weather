"""ADR-0009 properties for forecasts.periods (TASK-0019)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from hypothesis import given
from hypothesis import strategies as st

from forecasts.periods import ICONS, NarrativePeriod, icon, outlook, pair, period_doc
from forecasts.vintages import DailySummary

ZONE = ZoneInfo("America/Los_Angeles")
BASE = datetime(2026, 12, 24, 14, tzinfo=UTC)


def period(number: int, start: datetime, daytime: bool, short: str = "Rain") -> NarrativePeriod:
    return NarrativePeriod(
        number=number,
        name=f"P{number}",
        start=start,
        end=start + timedelta(hours=12),
        is_daytime=daytime,
        temperature_c=5.0,
        precip_probability_pct=40.0,
        wind_speed_ms=3.0,
        wind_dir_deg=180.0,
        short_forecast=short,
        detailed_forecast=f"Detail {number}.",
        issued_at=BASE,
    )


def summary(day: date) -> DailySummary:
    return DailySummary(day, 3.0, 8.0, 1.0, 40.0)


periods_strategy = st.lists(
    st.tuples(st.integers(0, 14 * 24), st.booleans()), min_size=0, max_size=20
).map(lambda items: [period(i + 1, BASE + timedelta(hours=h), d) for i, (h, d) in enumerate(items)])


@given(periods_strategy)
def test_each_period_lands_on_at_most_one_day_on_its_local_start_date(
    periods: list[NarrativePeriod],
) -> None:
    days = [summary(date(2026, 12, 24) + timedelta(days=i)) for i in range(16)]
    docs = outlook(days, periods, ZONE)
    placed: list[str] = []
    for d in docs:
        for kind in ("day_period", "night_period"):
            if d[kind] is not None:
                placed.append(d[kind]["name"])
    assert len(placed) == len(set(placed))
    by_name = {p.name: p for p in periods}
    for d in docs:
        for kind, daytime in (("day_period", True), ("night_period", False)):
            if d[kind] is None:
                continue
            p = by_name[d[kind]["name"]]
            assert p.start.astimezone(ZONE).date() == d["day"]
            assert p.is_daytime is daytime
            # The slot keeps the lowest-numbered candidate.
            rivals = [
                q.number
                for q in periods
                if q.start.astimezone(ZONE).date() == d["day"] and q.is_daytime is daytime
            ]
            assert p.number == min(rivals)
    # Every slot with a candidate is filled.
    assert len(pair(periods, ZONE)) == len(placed)


@given(st.text())
def test_icon_is_always_one_of_nine(text: str) -> None:
    assert icon(text) in ICONS
    assert len(ICONS) == 9


@pytest.mark.parametrize(
    ("text", "key"),
    [
        ("Sunny", "clear"),
        ("Clear", "clear"),
        ("Fair", "clear"),
        ("Mostly Sunny", "partly"),
        ("Partly Cloudy", "partly"),
        ("Mostly Clear", "partly"),
        ("Becoming Sunny", "partly"),
        ("Mostly Cloudy", "cloudy"),
        ("Overcast", "cloudy"),
        ("Light Rain Likely", "rain"),
        ("Patchy Drizzle", "rain"),
        ("Chance Light Rain then Partly Sunny", "rain"),
        ("Rain Showers Likely", "showers"),
        ("Chance Snow Showers", "snow"),
        ("Rain And Snow", "snow"),
        ("Freezing Drizzle", "snow"),
        ("Sleet", "snow"),
        ("Flurries", "snow"),
        ("Wintry Mix", "snow"),
        ("Blizzard", "snow"),
        ("Ice Pellets", "snow"),
        ("Showers And Thunderstorms", "thunder"),
        ("Chance T-storms", "thunder"),
        ("Patchy Fog", "fog"),
        ("Haze", "fog"),
        ("Areas Of Smoke", "fog"),
        ("Mist", "fog"),
        ("Breezy", "wind"),
        ("Windy", "wind"),
        ("Blustery", "wind"),
        ("Gusty Winds", "wind"),
        ("Tstorms", "thunder"),
        ("Mostly Cloudy then Light Rain", "rain"),
        ("Clouds", "cloudy"),
        ("", "cloudy"),
        ("Something New", "cloudy"),
    ],
)
def test_icon_wording(text: str, key: str) -> None:
    assert icon(text) == key


def test_period_doc_and_missing_slots() -> None:
    p = period(3, datetime(2026, 12, 25, 14, tzinfo=UTC), True, "Light Rain")
    assert period_doc(p) == {
        "number": 3,
        "name": "P3",
        "start": "2026-12-25T14:00:00+00:00",
        "end": "2026-12-26T02:00:00+00:00",
        "is_daytime": True,
        "temperature_c": 5.0,
        "pop": 40.0,
        "short": "Light Rain",
        "detailed": "Detail 3.",
        "icon": "rain",
    }
    [doc] = outlook([summary(date(2026, 12, 25))], [p], ZONE)
    assert doc["day"] == date(2026, 12, 25) and doc["temperature_max_c"] == 8.0
    assert doc["day_period"] == {
        "name": "P3",
        "short": "Light Rain",
        "detailed": "Detail 3.",
        "icon": "rain",
        "pop": 40.0,
    }
    assert doc["night_period"] is None
    # A night that starts at 18:00 local is that day's night, not the next day's.
    night = period(4, datetime(2026, 12, 26, 2, tzinfo=UTC), False)
    [doc] = outlook([summary(date(2026, 12, 25))], [p, night], ZONE)
    assert doc["night_period"]["name"] == "P4"
