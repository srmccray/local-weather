"""ADR-0009 properties for observations.aqi (TASK-0015)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from observations.aqi import (
    AIRNOW,
    CATEGORIES,
    HAZARDOUS,
    OPEN_METEO,
    AirReading,
    airnow_time,
    category,
    current,
    hourly,
    parse_airnow,
    parse_open_meteo,
    summarize,
)

NOW = datetime(2026, 12, 25, 19, 40, tzinfo=UTC)
HOUR = NOW.replace(minute=0)
ORDER = [name for _, name, _ in CATEGORIES] + [HAZARDOUS[0]]


@given(st.integers(min_value=0, max_value=1000), st.integers(min_value=0, max_value=1000))
def test_exactly_one_category_and_monotonic(a: int, b: int) -> None:
    low, high = sorted((a, b))
    assert ORDER.index(category(low)[0]) <= ORDER.index(category(high)[0])


@pytest.mark.parametrize(
    ("aqi", "name", "color"),
    [
        (0, "Good", "#00E400"),
        (50, "Good", "#00E400"),
        (51, "Moderate", "#FFFF00"),
        (100, "Moderate", "#FFFF00"),
        (101, "Unhealthy for Sensitive Groups", "#FF7E00"),
        (150, "Unhealthy for Sensitive Groups", "#FF7E00"),
        (151, "Unhealthy", "#FF0000"),
        (200, "Unhealthy", "#FF0000"),
        (201, "Very Unhealthy", "#8F3F97"),
        (300, "Very Unhealthy", "#8F3F97"),
        (301, "Hazardous", "#7E0023"),
        (999, "Hazardous", "#7E0023"),
    ],
)
def test_epa_band_edges(aqi: int, name: str, color: str) -> None:
    assert category(aqi) == (name, color)


def test_negative_aqi_is_rejected() -> None:
    with pytest.raises(ValueError, match="negative"):
        category(-1)


def reading(source: str, minutes_ago: int, parameter: str, aqi: int | None) -> AirReading:
    return AirReading(source, HOUR - timedelta(minutes=minutes_ago), parameter, aqi)


@given(
    st.integers(min_value=0, max_value=240),
    st.lists(st.integers(min_value=0, max_value=400), min_size=1, max_size=3),
)
def test_airnow_wins_exactly_when_recent(minutes_ago: int, values: list[int]) -> None:
    params = ["PM2.5", "OZONE", "PM10"][: len(values)]
    observed = [reading(AIRNOW, minutes_ago, p, v) for p, v in zip(params, values, strict=True)]
    model = [reading(OPEN_METEO, 0, "overall", 20)]
    got = current(observed + model, NOW)
    assert got is not None
    recent = NOW - (HOUR - timedelta(minutes=minutes_ago)) <= timedelta(hours=2)
    if recent:
        assert got.kind == "observed" and got.aqi == max(values)
        assert got.dominant in params and values[params.index(got.dominant)] == max(values)
    else:
        assert got.kind == "modelled" and got.aqi == 20


def test_model_fallbacks_and_dominant() -> None:
    assert current([], NOW) is None
    stale = [reading(OPEN_METEO, 120, "overall", 20)]
    assert current(stale, NOW) is None
    model = [
        reading(OPEN_METEO, 60, "overall", 10),
        reading(OPEN_METEO, 0, "overall", 40),
        reading(OPEN_METEO, 0, "PM2.5", 40),
        reading(OPEN_METEO, 0, "PM10", 12),
    ]
    got = current(model, NOW)
    assert got is not None and (got.aqi, got.dominant, got.time) == (40, "PM2.5", HOUR)
    assert got.category == "Good" and got.site is None
    future = AirReading(AIRNOW, NOW + timedelta(minutes=5), "PM2.5", 99)
    assert current([future, *model], NOW).kind == "modelled"  # type: ignore[union-attr]


def test_hourly_is_the_next_day_of_model_hours() -> None:
    rows = [AirReading(OPEN_METEO, HOUR + timedelta(hours=h), "overall", h) for h in range(-2, 30)]
    rows += [AirReading(OPEN_METEO, HOUR, "PM2.5", 1), AirReading(AIRNOW, HOUR, "PM2.5", 1)]
    got = hourly(rows, NOW)
    assert [r.aqi for r in got] == list(range(24))
    assert hourly(rows, NOW, 3)[-1].time == HOUR + timedelta(hours=2)


def test_parsing_open_meteo_and_airnow() -> None:
    payload = {
        "hourly": {
            "time": ["2026-12-25T19:00", "2026-12-25T20:00"],
            "us_aqi": [31, None],
            "pm2_5": [7.2, 7.4],
            "pm10": [7.3, 7.6],
            "us_aqi_pm2_5": [17, 18],
            "us_aqi_pm10": [3],
        }
    }
    rows = parse_open_meteo(payload)
    assert len(rows) == 6 and rows[0] == AirReading(OPEN_METEO, HOUR, "overall", 31)
    assert rows[1] == AirReading(OPEN_METEO, HOUR, "PM2.5", 17, 7.2)
    assert rows[2] == AirReading(OPEN_METEO, HOUR, "PM10", 3, 7.3)
    assert rows[3].aqi is None and rows[5].aqi is None and rows[5].concentration == 7.6
    assert parse_open_meteo({}) == []
    base = {"dateObserved": "2026-12-25", "hourObserved": "11:00", "siteName": "Port Townsend"}
    airnow = parse_airnow(
        [
            {**base, "localTimeZone": "PST", "parameterName": "PM2.5", "nowcastAQI": 13},
            {**base, "localTimeZone": "pdt", "parameterName": "O3", "nowcastAQI": 31},
            {**base, "localTimeZone": "PST", "parameterName": "CO", "nowcastAQI": 5},
            {**base, "localTimeZone": "PST", "parameterName": "PM10", "nowcastAQI": -1},
            {**base, "localTimeZone": "PST", "parameterName": "PM10"},
        ]
    )
    assert airnow == [
        AirReading(AIRNOW, HOUR, "PM2.5", 13, site="Port Townsend"),
        AirReading(AIRNOW, HOUR - timedelta(hours=1), "OZONE", 31, site="Port Townsend"),
    ]
    with pytest.raises(ValueError, match="time zone"):
        airnow_time({**base, "localTimeZone": "XYZ"})


def test_summary_lists_each_pollutant_once_worst_first() -> None:
    rows = [
        reading(AIRNOW, 60, "PM2.5", 50),
        reading(AIRNOW, 0, "PM2.5", 13),
        reading(AIRNOW, 0, "OZONE", 31),
        reading(AIRNOW, 0, "PM10", 31),
        AirReading(AIRNOW, NOW + timedelta(hours=1), "PM10", 99),
    ]
    summary = summarize(rows, NOW)
    assert [(r.parameter, r.aqi) for r in summary.pollutants] == [
        ("OZONE", 31),
        ("PM10", 31),
        ("PM2.5", 13),
    ]
    assert summary.current is not None and summary.current.dominant == "PM10"


def test_boundaries_zero_aqi_and_field_values() -> None:
    odd = datetime(2026, 12, 25, 19, 40, 17, 5, tzinfo=UTC)  # seconds and microseconds set
    model = [
        AirReading(OPEN_METEO, HOUR - timedelta(hours=1), "overall", 7),
        AirReading(OPEN_METEO, HOUR, "PM2.5", 4, 2.0),
    ]
    got = current(model, odd)
    assert got is not None and got.aqi == 7 and got.time == HOUR - timedelta(hours=1)
    assert got.color == "#00E400" and got.source == OPEN_METEO and got.dominant is None
    assert [r.aqi for r in hourly([AirReading(OPEN_METEO, HOUR, "overall", 3)], odd)] == [3]
    # An AirNow reading exactly at now, or exactly two hours old, still counts as observed.
    exact = AirReading(AIRNOW, NOW, "PM2.5", 0, site="Port Townsend")
    edge = AirReading(AIRNOW, NOW - timedelta(hours=2), "PM10", 5)
    assert current([exact], NOW).aqi == 0  # type: ignore[union-attr]
    assert current([exact], NOW).site == "Port Townsend"  # type: ignore[union-attr]
    assert current([edge], NOW).kind == "observed"  # type: ignore[union-attr]
    summary = summarize([exact, AirReading(OPEN_METEO, HOUR, "overall", 9)], NOW)
    assert [r.parameter for r in summary.pollutants] == ["PM2.5"] and len(summary.hourly) == 1
    # Zero is a valid AQI; a bad row does not stop the rows after it.
    base = {"dateObserved": "2026-12-25", "hourObserved": "11:00", "localTimeZone": "PST"}
    rows = parse_airnow(
        [
            {**base, "parameterName": "CO", "nowcastAQI": 3},
            {**base, "parameterName": "PM10", "nowcastAQI": 0},
        ]
    )
    assert [(r.parameter, r.aqi) for r in rows] == [("PM10", 0)]
    assert (
        parse_open_meteo({"hourly": {"time": ["2026-12-25T19:00"], "pm2_5": [None]}})[
            1
        ].concentration
        is None
    )
