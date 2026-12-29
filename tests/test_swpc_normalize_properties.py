"""TASK-0122: the Kp parser keeps only well-formed 3-hour UTC periods and never raises."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from importlib.resources import files
from typing import Any

from hypothesis import given
from hypothesis import strategies as st

from providers.swpc_normalize import KINDS, KpPeriod, parse_kp_forecast

RECORDED = json.loads((files("providers") / "fixtures" / "swpc" / "kp_forecast.json").read_text())

junk = st.recursive(
    st.none() | st.booleans() | st.integers() | st.floats() | st.text(max_size=8),
    lambda inner: st.lists(inner, max_size=3) | st.dictionaries(st.text(max_size=8), inner),
    max_leaves=6,
)
tags = st.datetimes(datetime(2020, 1, 1), datetime(2035, 1, 1)).map(
    lambda d: d.isoformat(timespec="seconds")
) | st.text(max_size=20)
rows = st.fixed_dictionaries(
    {
        "time_tag": tags | junk,
        "kp": st.floats(-2, 12) | st.integers(-2, 12) | junk,
        "observed": st.sampled_from([*sorted(KINDS), "guess"]) | junk,
        "noaa_scale": st.sampled_from([None, "G1", "G2", ""]) | junk,
    }
)


def valid(p: KpPeriod) -> bool:
    return (
        p.start.tzinfo == UTC
        and p.start.hour % 3 == 0
        and p.start.minute == p.start.second == p.start.microsecond == 0
        and 0 <= p.kp <= 9
        and p.kind in KINDS
    )


@given(st.lists(rows | junk, max_size=30) | junk)
def test_every_kept_period_is_a_utc_3_hour_period_and_nothing_raises(body: Any) -> None:
    periods = parse_kp_forecast(body)
    assert all(valid(p) for p in periods)
    starts = [p.start for p in periods]
    assert starts == sorted(set(starts))


@given(st.lists(st.integers(0, 27), min_size=1, max_size=30), st.integers(0, 2000))
def test_well_formed_rows_are_all_kept(thirds: list[int], offset: int) -> None:
    base = datetime(2026, 12, 1) + timedelta(hours=3 * offset)
    body = [
        {
            "time_tag": (base + timedelta(hours=3 * i)).isoformat(),
            "kp": round(t / 3, 2),
            "observed": "predicted",
            "noaa_scale": None,
        }
        for i, t in enumerate(thirds)
    ]
    periods = parse_kp_forecast(body)
    assert [p.kp for p in periods] == [round(t / 3, 2) for t in thirds]
    assert periods[0].start == base.replace(tzinfo=UTC)


def test_the_recorded_forecast_parses_whole() -> None:
    periods = parse_kp_forecast(RECORDED)
    assert len(periods) == len(RECORDED) == 81
    assert {p.kind for p in periods} == KINDS


def test_rows_off_the_3_hour_grid_or_out_of_range_are_dropped() -> None:
    good = {
        "time_tag": "2026-12-28T03:00:00",
        "kp": 5.67,
        "observed": "predicted",
        "noaa_scale": "G2",
    }
    bad = [
        {**good, "time_tag": "2026-12-28T04:00:00"},
        {**good, "time_tag": "2026-12-28T03:30:00"},
        {**good, "kp": 9.01},
        {**good, "kp": -0.01},
        {**good, "kp": True},
        {**good, "kp": "5"},
        {**good, "observed": "forecast"},
        {**good, "time_tag": 20261228},
        "not a row",
    ]
    [kept] = parse_kp_forecast([good, *bad])
    assert (kept.kp, kept.scale) == (5.67, "G2")
    edge = parse_kp_forecast(
        [{**good, "kp": 0}, {**good, "time_tag": "2026-12-28T06:00:00", "kp": 9}]
    )
    assert [p.kp for p in edge] == [0.0, 9.0]
    assert parse_kp_forecast([{**good, "noaa_scale": ""}])[0].scale is None
    offset = parse_kp_forecast([{**good, "time_tag": "2026-12-28T05:00:00+02:00"}])
    assert offset[0].start == datetime(2026, 12, 28, 3, tzinfo=UTC)
    later = parse_kp_forecast([good, {**good, "kp": 2.0}])
    assert [p.kp for p in later] == [2.0]
