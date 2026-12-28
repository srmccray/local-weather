"""TASK-0050 invariants: a partial rollup never wins while a usable record exists."""

from __future__ import annotations

from datetime import date

from hypothesis import given
from hypothesis import strategies as st

from almanac.history import MODELLED, OBSERVED, DailyNormal, DailyRecord
from almanac.history_days import (
    COUPEVILLE,
    ERA5,
    MIN_HOURS,
    NWS_OBSERVED,
    PARTIAL,
    day_doc,
    days_doc,
    usable,
)

DAY = date(2026, 12, 10)
temps = st.one_of(st.none(), st.floats(-20, 40, allow_nan=False))


def rollup(hours: int | None, tmax: float | None = 5.0) -> DailyRecord:
    return DailyRecord(NWS_OBSERVED, "KPAE", DAY, OBSERVED, tmax, 1.0, 0.4, hours=hours)


others = st.lists(
    st.builds(
        lambda source, tmax: DailyRecord(source, "x", DAY, MODELLED, tmax, 0.0, 1.0),
        st.sampled_from([ERA5, COUPEVILLE]),
        temps,
    ),
    max_size=2,
    unique_by=lambda r: r.source,
)


@given(st.one_of(st.none(), st.integers(0, 25)), temps, others)
def test_partial_never_wins_over_a_usable_record(hours, tmax, rest) -> None:
    records = [rollup(hours, tmax), *rest]
    label = day_doc(DAY, records, None)["sources"]["temperature"]
    if any(usable(r) and r.tmax_c is not None for r in records):
        assert label is not None and label["kind"] != PARTIAL
    if label is not None and label["kind"] == PARTIAL:
        assert label["hours"] == hours and hours < MIN_HOURS


@given(st.integers(MIN_HOURS, 25), st.integers(0, 7), others)
def test_more_hours_keep_the_rollup(hours, extra, rest) -> None:
    for h in (hours, hours + extra):
        label = day_doc(DAY, [rollup(h), *rest], None)["sources"]["temperature"]
        assert label == {"source": NWS_OBSERVED, "station": "KPAE", "kind": OBSERVED}


def test_the_boundary_is_eighteen_hours() -> None:
    era5 = DailyRecord(ERA5, "e", DAY, MODELLED, 9.0, 3.0, 1.0)
    pick = lambda h: day_doc(DAY, [rollup(h), era5], None)  # noqa: E731
    assert pick(17)["sources"]["temperature"]["source"] == ERA5
    assert pick(18)["sources"]["temperature"]["source"] == NWS_OBSERVED
    assert pick(17)["tmax_c"] == 9.0 and pick(18)["tmax_c"] == 5.0
    alone = day_doc(DAY, [rollup(17)], None)["sources"]
    assert alone["temperature"] == alone["precip"]
    assert alone["temperature"] == {
        "source": NWS_OBSERVED,
        "station": "KPAE",
        "kind": PARTIAL,
        "hours": 17,
    }
    # Rows from before hours were stored are treated as complete.
    assert usable(rollup(None)) and not usable(rollup(0))


def test_anomaly_degree_days_and_a_one_day_range() -> None:
    record = DailyRecord(ERA5, "e", DAY, MODELLED, 10.0, 0.333, 1.0)
    normal = DailyNormal("USC00451783", 12, 10, 8.0, 1.0, 2.0)
    doc = day_doc(DAY, [record], normal)
    # (10 + 0.333) / 2 - (8 + 1) / 2 = 0.6665, to two places.
    assert doc["anomaly_c"] == 0.67
    # 10 °C / 0.333 °C is a 41.3 °F mean: 23.7 heating degree days from both values.
    assert doc["hdd"] == 23.7 and doc["cdd"] == 0.0
    assert [d["date"] for d in days_doc(DAY, DAY, [record], {})] == [DAY]
