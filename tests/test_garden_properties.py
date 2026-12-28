"""TASK-0082 invariants for the growing season (almanac.garden)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from hypothesis import given
from hypothesis import strategies as st

from almanac.garden import (
    Chill,
    Season,
    c_to_f,
    chill_hours,
    garden_doc,
    gdd,
    hourly_means,
    season_gdd,
    season_start,
    soil_doc,
)  # fmt: skip

temps = st.floats(-30, 45, allow_nan=False)
LA = ZoneInfo("America/Los_Angeles")


@given(temps, temps)
def test_gdd_is_bounded(a: float, b: float) -> None:
    assert 0 <= gdd(a, b) <= 36


@given(temps, temps, st.floats(0, 10, allow_nan=False))
def test_gdd_is_monotonic(a: float, b: float, up: float) -> None:
    assert gdd(a + up, b) >= gdd(a, b) - 1e-9
    assert gdd(a, b + up) >= gdd(a, b) - 1e-9


@pytest.mark.parametrize(
    ("hi_f", "lo_f", "want"),
    [(50, 50, 0), (40, 30, 0), (70, 50, 10), (70, 40, 10), (86, 50, 18), (100, 60, 23),
     (100, 90, 36), (60, 55, 7.5), (51.8, 50, 0.9)],
)  # fmt: skip
def test_gdd_by_hand(hi_f: float, lo_f: float, want: float) -> None:
    assert gdd((hi_f - 32) * 5 / 9, (lo_f - 32) * 5 / 9) == pytest.approx(want)
    assert c_to_f(100) == 212 and c_to_f(-40) == -40


days_st = st.lists(
    st.tuples(st.integers(0, 400), st.one_of(st.none(), temps), st.one_of(st.none(), temps)),
    max_size=40, unique_by=lambda x: x[0],
)  # fmt: skip


@given(days_st)
def test_season_is_the_sum_of_its_days(raw) -> None:
    today = date(2026, 12, 24)
    days = [
        {"date": today - timedelta(days=k), "tmax_c": hi, "tmin_c": lo,
         "normal_tmax_c": 10.0, "normal_tmin_c": 5.0}
        for k, hi, lo in raw
    ]  # fmt: skip
    s = season_gdd(days, today)
    inside = [d for d in days if d["date"] >= date(2026, 1, 1)]
    assert s.days == len(inside)
    assert s.missing == sum(1 for d in inside if d["tmax_c"] is None or d["tmin_c"] is None)
    full = [d for d in inside if d["tmax_c"] is not None and d["tmin_c"] is not None]
    assert s.total_f == pytest.approx(sum(gdd(d["tmax_c"], d["tmin_c"]) for d in full))
    assert s.normal_f == (pytest.approx(len(inside) * gdd(10.0, 5.0)) if inside else None)


def test_season_edges() -> None:
    today = date(2026, 6, 1)

    def day(d: date, **kw: float | None) -> dict[str, object]:
        base = {
            "date": d,
            "tmax_c": 25.0,
            "tmin_c": 15.0,
            "normal_tmax_c": 20.0,
            "normal_tmin_c": 12.0,
        }
        return {**base, **kw}

    s = season_gdd(
        [day(date(2025, 12, 31)), day(date(2026, 1, 1)), day(today), day(date(2026, 6, 2))], today
    )
    assert (s.since, s.days, s.missing) == (date(2026, 1, 1), 2, 0)
    assert s.total_f == pytest.approx(2 * gdd(25, 15)) and s.normal_f == pytest.approx(
        2 * gdd(20, 12)
    )
    gap = season_gdd([day(today, normal_tmax_c=None), day(date(2026, 5, 1), tmin_c=None)], today)
    assert (gap.normal_f, gap.missing, gap.days) == (None, 1, 2)
    assert gap.total_f == pytest.approx(gdd(25, 15))
    assert season_gdd([day(today, normal_tmin_c=None)], today).normal_f is None
    assert season_gdd([], today) == Season(date(2026, 1, 1), 0.0, None, 0, 0)


@pytest.mark.parametrize(
    ("today", "start"),
    [(date(2026, 12, 24), date(2026, 11, 1)), (date(2026, 11, 1), date(2026, 11, 1)),
     (date(2026, 10, 31), date(2025, 11, 1)), (date(2027, 3, 1), date(2026, 11, 1))],
)  # fmt: skip
def test_season_start(today: date, start: date) -> None:
    assert season_start(today) == start


T0 = datetime(2026, 11, 1, 7, tzinfo=UTC)  # local midnight, Nov 1
hour_temps = st.lists(st.floats(-10, 20, allow_nan=False), max_size=60)


@given(hour_temps, hour_temps, st.integers(0, 80))
def test_chill_is_bounded_and_counts_each_hour_once(m, o, offset) -> None:
    now = T0 + timedelta(hours=100)
    modelled = [(T0 + timedelta(hours=i), v) for i, v in enumerate(m)]
    observed = [(T0 + timedelta(hours=offset + i), v) for i, v in enumerate(o)]
    c = chill_hours(modelled, observed, date(2026, 11, 5), LA, now)
    assert 0 <= c.estimated <= c.hours <= 101
    last = modelled[-1][0] if modelled else None
    newer = [(t, v) for t, v in observed if (last is None or t > last) and t <= now]
    assert c.estimated == sum(1 for _, v in newer if c_to_f(v) <= 45)
    assert c.hours - c.estimated == sum(1 for _, v in modelled if c_to_f(v) <= 45)


def test_chill_edges_by_hand() -> None:
    now = T0 + timedelta(hours=10)
    seven = (45 - 32) * 5 / 9
    modelled = [
        (T0 - timedelta(hours=1), 0.0),
        (T0, seven),
        (T0 + timedelta(hours=1), seven + 0.01),
    ]
    observed = [
        (T0 + timedelta(hours=1), 0.0),
        (T0 + timedelta(hours=2), 0.0),
        (now + timedelta(hours=1), 0.0),
    ]
    c = chill_hours(modelled, observed, date(2026, 11, 1), LA, now)
    assert c == Chill(date(2026, 11, 1), 2, 1, T0 + timedelta(hours=2))
    none = chill_hours([], [], date(2026, 11, 1), LA, now)
    assert none == Chill(date(2026, 11, 1), 0, 0, None)
    only_obs = chill_hours([], [(T0, 1.0), (now, 1.0)], date(2026, 11, 1), LA, now)
    assert (only_obs.hours, only_obs.estimated, only_obs.through) == (2, 2, now)


def test_hourly_means_and_document() -> None:
    t = datetime(2026, 12, 1, 3, 6, 30, 5, tzinfo=UTC)
    rows = [
        (t, 1.0),
        (t + timedelta(minutes=30), 3.0),
        (t + timedelta(hours=1), None),
        (t - timedelta(hours=1), 5.0),
    ]
    assert hourly_means(rows) == [
        (datetime(2026, 12, 1, 2, tzinfo=UTC), 5.0),
        (datetime(2026, 12, 1, 3, tzinfo=UTC), 2.0),
    ]
    doc = garden_doc(
        Season(date(2026, 1, 1), 1234.56, 1100.04, 358, 2), Chill(date(2026, 11, 1), 300, 12, t)
    )
    assert doc == {
        "soil": None,
        "gdd": {"base_f": 50.0, "cap_f": 86.0, "since": "2026-01-01", "total_f": 1234.6,
                "normal_f": 1100.0, "days": 358, "missing": 2},
        "chill": {"threshold_f": 45.0, "since": "2026-11-01", "hours": 300, "estimated": 12,
                  "through": t.isoformat()},
    }  # fmt: skip
    empty = garden_doc(
        Season(date(2026, 1, 1), 0.0, None, 0, 0), Chill(date(2026, 11, 1), 0, 0, None)
    )
    assert empty["gdd"]["normal_f"] is None and empty["chill"]["through"] is None


def test_soil_now_and_days() -> None:
    now = datetime(2026, 12, 25, 18, 20, tzinfo=UTC)  # 10:20 PST
    start = datetime(2026, 12, 25, 8, tzinfo=UTC)  # local midnight, Dec 25
    hours: list[tuple[datetime, float | None]] = [
        (start + timedelta(hours=i), 4.0 + (i % 24) / 10) for i in range(24 * 3 + 11)
    ]
    hours.append((start + timedelta(hours=200), None))
    doc = soil_doc(hours, now, LA)
    assert doc["depth_cm"] == 6 and doc["now_c"] == pytest.approx(5.0)
    means = [d["mean_c"] for d in doc["days"]]
    assert means[:3] == [5.1, 5.1, 5.1] and means[3:] == [None] * 4  # 11 hours on day 4
    assert [d["date"] for d in doc["days"]][:2] == ["2026-12-25", "2026-12-26"]
    day4 = start + timedelta(days=3)
    twelve = soil_doc([(day4 + timedelta(hours=k), 1.0) for k in range(12)], now, LA)
    eleven = soil_doc([(day4 + timedelta(hours=k), 1.0) for k in range(11)], now, LA)
    assert twelve["days"][3]["mean_c"] == 1.0 and eleven["days"][3]["mean_c"] is None
    far = soil_doc([(now + timedelta(minutes=61), 3.0)], now, LA)
    assert far["now_c"] is None
    close = soil_doc([(now - timedelta(minutes=60), 3.0), (now + timedelta(hours=3), 9.0)], now, LA)
    assert close["now_c"] == 3.0
    assert soil_doc([], now, LA)["now_c"] is None
