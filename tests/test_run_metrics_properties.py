"""Hypothesis invariants for the collector's EMF document (TASK-0044, ADR-0009)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from ingestion.run_metrics import NAMESPACE, OBSERVATION_AGE, emf_document

moments = st.datetimes(
    min_value=datetime(2000, 1, 1), max_value=datetime(2100, 1, 1), timezones=st.just(UTC)
)


@given(
    st.booleans(),
    st.integers(-5, 10_000),
    st.none() | st.timedeltas(timedelta(0), timedelta(days=60)),
    moments,
)
def test_document_is_valid_emf(ok: bool, rows: int, age: timedelta | None, now: datetime) -> None:
    newest = None if age is None else now - age
    doc = json.loads(
        json.dumps(
            emf_document(
                function_name="fn", ok=ok, rows_written=rows, newest_observed_at=newest, now=now
            )
        )
    )
    [directive] = doc["_aws"]["CloudWatchMetrics"]
    assert directive["Namespace"] == NAMESPACE
    assert doc["_aws"]["Timestamp"] == int(now.timestamp() * 1000)
    for metric in directive["Metrics"]:
        assert isinstance(doc[metric["Name"]], int | float)
    for dimension in directive["Dimensions"][0]:
        assert isinstance(doc[dimension], str)
    assert doc["CollectorRunOk"] == (1 if ok else 0)
    assert doc["RowsWritten"] == max(rows, 0)
    if age is None:
        assert OBSERVATION_AGE not in doc
    else:
        assert doc[OBSERVATION_AGE] == pytest.approx(age.total_seconds())


@given(moments, st.timedeltas(timedelta(seconds=1), timedelta(days=1)))
def test_future_observations_clamp_to_zero_age(now: datetime, ahead: timedelta) -> None:
    doc = emf_document(
        function_name="fn", ok=True, rows_written=1, newest_observed_at=now + ahead, now=now
    )
    assert doc[OBSERVATION_AGE] == 0.0


def test_naive_times_are_rejected() -> None:
    naive = datetime(2026, 12, 25, 5)
    with pytest.raises(ValueError, match="timezone-aware"):
        emf_document(
            function_name="fn", ok=True, rows_written=0, newest_observed_at=None, now=naive
        )
    with pytest.raises(ValueError, match="timezone-aware"):
        emf_document(
            function_name="fn",
            ok=True,
            rows_written=0,
            newest_observed_at=naive,
            now=naive.replace(tzinfo=UTC),
        )
