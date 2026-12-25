"""Properties of the water year (TASK-0027)."""

from __future__ import annotations

from datetime import date, timedelta

from hypothesis import given
from hypothesis import strategies as st

from almanac.history import DailyNormal
from almanac.water_year import (
    accumulate,
    complete_years,
    context,
    normal_series,
    percent_of_normal,
    water_year,
    water_year_doc,
    water_year_start,
    window_days,
)

days = st.dates(date(1900, 1, 1), date(2100, 12, 31))


@given(days)
def test_the_water_year_starts_on_the_latest_october_first(day: date) -> None:
    start = water_year_start(day)
    assert (start.month, start.day) == (10, 1) and start <= day
    assert (day - start).days < 366
    assert water_year(day) == start.year + 1


def test_water_year_boundaries() -> None:
    assert water_year_start(date(2026, 9, 30)) == date(2025, 10, 1)
    assert water_year_start(date(2026, 10, 1)) == date(2026, 10, 1)
    assert water_year(date(2026, 12, 24)) == 2027
    assert water_year(date(2027, 9, 30)) == 2027


def test_window_days() -> None:
    assert window_days(2027, 10, 1) == 1
    assert window_days(2027, 12, 24) == 85
    assert window_days(2027, 9, 30) == 365
    assert window_days(2024, 9, 30) == 366  # water year 2024 has Feb 29, 2024
    assert window_days(2027, 2, 29) == window_days(2027, 2, 28)
    assert window_days(2024, 2, 29) == window_days(2024, 2, 28) + 1
    assert window_days(2000, 3, 1) - window_days(2000, 2, 28) == 2  # 2000 is a leap year
    assert window_days(1900, 3, 1) - window_days(1900, 2, 28) == 1  # 1900 is not


rain = st.lists(st.one_of(st.none(), st.floats(0, 100, allow_nan=False)), max_size=60)


@given(rain)
def test_the_running_total_never_falls_and_counts_gaps(values: list[float | None]) -> None:
    totals, missing = accumulate(values)
    assert len(totals) == len(values)
    assert missing == sum(v is None for v in values)
    assert all(b >= a for a, b in zip(totals, totals[1:], strict=False))
    if totals:
        assert abs(totals[-1] - sum(v for v in values if v is not None)) < 0.01 * len(values) + 0.01


def test_accumulate_example() -> None:
    assert accumulate([1.0, None, 2.5]) == ([1.0, 1.0, 3.5], 1)
    assert accumulate([]) == ([], 0)


def normals(mm: float) -> dict[tuple[int, int], DailyNormal]:
    leap = [date(2024, 1, 1) + timedelta(days=i) for i in range(366)]
    return {(d.month, d.day): DailyNormal("X", d.month, d.day, 10, 5, mm) for d in leap}


def test_normal_series() -> None:
    assert normal_series(normals(1.0), date(2026, 10, 1), date(2026, 10, 3)) == [1.0, 2.0, 3.0]
    # Feb 29 adds only in a leap year.
    assert normal_series(normals(1.0), date(2027, 2, 28), date(2027, 3, 1)) == [1.0, 2.0]
    assert normal_series(normals(1.0), date(2028, 2, 28), date(2028, 3, 1)) == [1.0, 2.0, 3.0]
    gap = {**normals(1.0), (10, 2): DailyNormal("X", 10, 2, 10, 5, None)}
    gap.pop((10, 3))
    assert normal_series(gap, date(2026, 10, 1), date(2026, 10, 4)) == [1.0, 1.0, 1.0, 2.0]


@given(st.floats(0, 5000, allow_nan=False), st.floats(0.01, 5000, allow_nan=False))
def test_percent_of_normal(observed: float, normal: float) -> None:
    pct = percent_of_normal(observed, normal)
    assert pct == round(100 * observed / normal)
    assert percent_of_normal(observed, 0) is None and percent_of_normal(observed, -1) is None


def test_complete_years_need_95_percent_and_precede_this_year() -> None:
    need = window_days(2001, 9, 30)  # 365
    totals = {
        2000: (10.0, 366),
        2001: (11.0, need),
        2002: (12.0, -(-95 * need // 100)),
        2003: (13.0, -(-95 * need // 100) - 1),
        2027: (14.0, 365),
    }
    assert complete_years(totals, 9, 30, 2027) == {2000: 10.0, 2001: 11.0, 2002: 12.0}
    assert complete_years(totals, 9, 30, 2001) == {2000: 10.0}


def test_context_ranks_and_breaks_ties_toward_recent_years() -> None:
    full = {1950: (100.0, 365), 1951: (300.0, 365), 1952: (100.0, 366), 1953: (300.0, 365)}
    window = {1950: (10.0, 85), 1951: (30.0, 85), 1952: (20.0, 85), 1953: (5.0, 10)}
    ctx = context(full, window, date(2026, 12, 24), 25.0)
    assert ctx is not None
    assert ctx["wettest"] == {"water_year": 1953, "total_mm": 300.0}
    assert ctx["driest"] == {"water_year": 1952, "total_mm": 100.0}
    assert ctx["rank"] == 2 and ctx["of"] == 4
    assert (ctx["first_year"], ctx["last_year"]) == (1950, 1953)
    assert context({}, window, date(2026, 12, 24), 1.0) is None
    assert context(full, {}, date(2026, 12, 24), 1.0) is None
    assert context(full, window, date(2026, 12, 24), 30.0)["rank"] == 1  # type: ignore[index]


def test_water_year_doc() -> None:
    def day(d: date, mm: float | None, source: str | None) -> dict[str, object]:
        precip = {"source": source, "station": "s", "kind": "observed"} if source else None
        return {"date": d, "precip_mm": mm, "sources": {"temperature": None, "precip": precip}}

    rows = [
        day(date(2026, 10, 1), 2.0, "cocorahs-greenbank"),
        day(date(2026, 10, 2), None, None),
        day(date(2026, 10, 4), 1.0, "era5"),
    ]
    doc = water_year_doc(date(2026, 10, 4), rows, normals(1.0), {}, {})
    assert (doc["water_year"], doc["start"], doc["through"]) == (
        2027,
        date(2026, 10, 1),
        date(2026, 10, 4),
    )
    assert [p["cumulative_mm"] for p in doc["series"]] == [2.0, 2.0, 2.0, 3.0]
    assert [p["normal_mm"] for p in doc["series"]] == [1.0, 2.0, 3.0, 4.0]
    assert [p["source"] for p in doc["series"]] == ["cocorahs-greenbank", None, None, "era5"]
    assert doc["series"][0]["date"] == date(2026, 10, 1)
    assert doc["total_mm"] == 3.0 and doc["normal_to_date_mm"] == 4.0
    assert doc["percent_of_normal"] == 75 and doc["missing_days"] == 2
    assert doc["sources"] == {"cocorahs-greenbank": 1, "era5": 1}
    assert doc["context"] is None
