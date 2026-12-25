"""ADR-0009 properties for ingestion.backfill_plan and almanac.history (TASK-0016)."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from almanac.history import (
    MODELLED,
    OBSERVED,
    DailyNormal,
    DailyRecord,
    acis_value,
    era5_station,
    f_to_c,
    in_to_mm,
    parse_acis,
    parse_era5,
    parse_normals,
)
from ingestion.backfill_plan import Span, chunks, remaining

days = st.dates(min_value=date(1890, 1, 1), max_value=date(2030, 12, 31))


@given(days, days, st.integers(min_value=1, max_value=15))
def test_chunks_cover_the_range_exactly_once(a: date, b: date, years: int) -> None:
    start, end = sorted((a, b))
    parts = list(chunks(start, end, years))
    assert parts[0][0] == start and parts[-1][1] == end
    for (_, e1), (s2, _) in zip(parts, parts[1:], strict=False):
        assert s2 == e1 + timedelta(days=1)
    for s, e in parts:
        assert s <= e and e.year - s.year < years
    assert all(s.timetuple().tm_yday == 1 for s, _ in parts[1:])


def test_chunk_sizes_and_empty_ranges() -> None:
    assert list(chunks(date(1940, 1, 1), date(1959, 12, 31), 10)) == [
        (date(1940, 1, 1), date(1949, 12, 31)),
        (date(1950, 1, 1), date(1959, 12, 31)),
    ]
    assert list(chunks(date(1895, 11, 1), date(1896, 2, 1), 1)) == [
        (date(1895, 11, 1), date(1895, 12, 31)),
        (date(1896, 1, 1), date(1896, 2, 1)),
    ]
    assert list(chunks(date(2000, 1, 2), date(2000, 1, 1), 1)) == []
    assert list(chunks(date(2000, 1, 1), date(2000, 1, 1), 1)) == [(date(2000, 1, 1),) * 2]
    with pytest.raises(ValueError, match="at least one year"):
        list(chunks(date(2000, 1, 1), date(2001, 1, 1), 0))


@given(days, days, st.one_of(st.none(), days), st.one_of(st.none(), days))
def test_remaining_never_repeats_completed_days(
    a: date, b: date, done: date | None, until: date | None
) -> None:
    start, end = sorted((a, b))
    span = Span("s", start, end)
    todo = remaining(span, done, until)
    if todo is None:
        return
    lo, hi = todo
    assert start <= lo <= hi <= end
    assert done is None or lo > done
    assert until is None or hi <= until


def test_remaining_edges() -> None:
    span = Span("era5", date(1940, 1, 1), date(2026, 12, 18))
    assert remaining(span, None) == (date(1940, 1, 1), date(2026, 12, 18))
    assert remaining(span, date(1990, 12, 31)) == (date(1991, 1, 1), date(2026, 12, 18))
    assert remaining(span, date(1990, 12, 31), date(1995, 12, 31)) == (
        date(1991, 1, 1),
        date(1995, 12, 31),
    )
    assert remaining(span, date(2026, 12, 17)) == (date(2026, 12, 18),) * 2
    assert remaining(span, date(2026, 12, 18)) is None
    assert remaining(span, date(1930, 1, 1)) == (date(1940, 1, 1), date(2026, 12, 18))


@given(st.floats(min_value=-60, max_value=130, allow_nan=False))
def test_fahrenheit_round_trips(f: float) -> None:
    assert abs(f_to_c(f) * 9 / 5 + 32 - f) < 0.05


@given(st.floats(min_value=0, max_value=40, allow_nan=False))
def test_inches_round_trip(inches: float) -> None:
    assert abs(in_to_mm(inches) / 25.4 - inches) < 0.05


@pytest.mark.parametrize(
    ("raw", "value", "flags"),
    [
        ("0.10", 0.1, ()),
        ("T", 0.0, ("trace",)),
        ("M", None, ()),
        ("S", None, ()),
        ("", None, ()),
        ("1.25A", 1.25, ("accumulated",)),
        ("garbage", None, ()),
        (" 52 ", 52.0, ()),
    ],
)
def test_acis_values(raw: str, value: float | None, flags: tuple[str, ...]) -> None:
    assert acis_value(raw) == (value, flags)


def test_parse_acis_converts_and_flags() -> None:
    payload = {
        "data": [
            ["1895-11-01", "52", "46", "0.10", "M"],
            ["1895-11-07", "45", "40", "T", "1.0A"],
            ["1896-01-25", "M", "34", "M", "T"],
            ["1896-01-26", "50", "40", "-0.5", "0"],
        ]
    }
    elems = ["maxt", "mint", "pcpn", "snow"]
    rows = parse_acis(payload, "acis-coupeville", "USC00451783", elems)
    assert rows[0] == DailyRecord(
        "acis-coupeville", "USC00451783", date(1895, 11, 1), OBSERVED, 11.11, 7.78, 2.54, None
    )
    assert rows[1].precip_mm == 0.0 and rows[1].snow_mm == 25.4
    assert rows[1].flags == ("precip_trace", "snow_accumulated")
    assert rows[2].tmax_c is None and rows[2].tmin_c == 1.11 and rows[2].precip_mm is None
    assert rows[2].flags == ("snow_trace",)
    assert rows[3].precip_mm == 0.0  # a negative amount is never stored
    only = parse_acis(
        {"data": [["2026-12-01", "0.61"]]}, "cocorahs-greenbank", "US1WAIS0022", ["pcpn"]
    )
    assert only == [
        DailyRecord(
            "cocorahs-greenbank", "US1WAIS0022", date(2026, 12, 1), OBSERVED, precip_mm=15.49
        )
    ]
    assert parse_acis({}, "s", "x", elems) == []


def test_parse_era5_and_normals() -> None:
    payload = {
        "latitude": 48.25,
        "longitude": -122.5,
        "daily": {
            "time": ["1940-01-01", "1940-01-02"],
            "temperature_2m_max": [2.2, None],
            "temperature_2m_min": [-2.2, 1.0],
            "precipitation_sum": [6.2, 0.0],
            "snowfall_sum": [0.35, None],
            "wind_speed_10m_max": [7.5],
        },
    }
    rows = parse_era5(payload)
    assert era5_station(payload) == "era5:48.25,-122.50"
    assert rows[0] == DailyRecord(
        "era5", "era5:48.25,-122.50", date(1940, 1, 1), MODELLED, 2.2, -2.2, 6.2, 3.5, 7.5
    )
    assert rows[1].tmax_c is None and rows[1].snow_mm is None and rows[1].wind_max_ms is None
    assert parse_era5({"latitude": 1, "longitude": 2}) == []
    normals = parse_normals(
        {
            "data": [
                ["2020-01-01", "43", "36", "0.08"],
                ["2020-02-29", "48", "37", "M"],
                ["2020-03-01", "M", "M"],
            ]
        },
        "USC00451783",
    )
    assert normals == [
        DailyNormal("USC00451783", 1, 1, 6.11, 2.22, 2.03),
        DailyNormal("USC00451783", 2, 29, 8.89, 2.78, None),
        DailyNormal("USC00451783", 3, 1, None, None, None),
    ]
