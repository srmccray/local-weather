"""TASK-0051 invariants for history coverage."""

from __future__ import annotations

from datetime import date, timedelta

from hypothesis import given
from hypothesis import strategies as st

from almanac.history import MODELLED, OBSERVED, DailyRecord
from almanac.history_coverage import ERA5_LAG, coverage, era5_through

TODAY = date(2026, 12, 24)
ERA5 = {"source": "era5", "station": "e", "kind": MODELLED}
PARTIAL = {"source": "nws-observed", "station": "KPAE", "kind": "partial", "hours": 7}
labels = st.sampled_from([None, ERA5, PARTIAL])


def days_from(labels_: list) -> list[dict]:
    n = len(labels_)
    return [
        {"date": TODAY - timedelta(days=n - 1 - i), "sources": {"temperature": label}}
        for i, label in enumerate(labels_)
    ]


@given(st.lists(labels, max_size=40))
def test_overdue_is_old_missing_days(labels_: list) -> None:
    doc = coverage(days_from(labels_), TODAY, None)
    assert set(doc["overdue"]) <= set(doc["missing"])
    assert all(d <= TODAY - timedelta(days=ERA5_LAG) for d in doc["overdue"])
    assert all(d < TODAY for d in doc["missing"])
    old_missing = [d for d in doc["missing"] if (TODAY - d).days >= ERA5_LAG]
    assert doc["overdue"] == old_missing


@given(st.lists(labels, min_size=1, max_size=40), st.data())
def test_filling_a_day_removes_only_it(labels_: list, data: st.DataObject) -> None:
    days = days_from(labels_)
    before = coverage(days, TODAY, None)
    if not before["missing"]:
        return
    filled = data.draw(st.sampled_from(before["missing"]))
    for d in days:
        if d["date"] == filled:
            d["sources"]["temperature"] = ERA5
    after = coverage(days, TODAY, None)
    assert after["missing"] == [d for d in before["missing"] if d != filled]
    assert after["overdue"] == [d for d in before["overdue"] if d != filled]


def test_boundaries_and_era5_through() -> None:
    days = days_from([None] * 9)  # TODAY-8 .. TODAY
    doc = coverage(days, TODAY, date(2026, 12, 1))
    assert doc["missing"] == [TODAY - timedelta(days=n) for n in range(8, 0, -1)]
    # Exactly ERA5_LAG (7) days old is overdue; 6 is still pending.
    assert doc["overdue"] == [TODAY - timedelta(days=8), TODAY - timedelta(days=7)]
    assert doc["era5_through"] == date(2026, 12, 1)
    assert coverage(days, TODAY, None, lag=8)["overdue"] == [TODAY - timedelta(days=8)]
    records = [
        DailyRecord("era5", "e", date(2026, 12, 3), MODELLED, 5.0),
        DailyRecord("era5", "e", date(2026, 12, 9), MODELLED, None, precip_mm=1.0),
        DailyRecord("nws-observed", "KPAE", date(2026, 12, 20), OBSERVED, 5.0),
        DailyRecord("era5", "e", date(2026, 12, 1), MODELLED, 4.0),
    ]
    assert era5_through(records) == date(2026, 12, 3)
    assert era5_through([]) is None
