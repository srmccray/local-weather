"""ADR-0009 properties for observations.aggregate: a commutative, idempotent upsert."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from hypothesis import given
from hypothesis import strategies as st

from observations.aggregate import (
    Change,
    ObservationKey,
    ObservationRecord,
    ObservationValues,
    StoredObservation,
    plan_ingest,
    resolve,
    sort_key,
)

BASE = datetime(2026, 12, 1, tzinfo=UTC)
keys = st.builds(
    ObservationKey,
    source=st.sampled_from(["nws:K0S9", "nws:KNUW"]),
    station=st.sampled_from(["K0S9", "KNUW"]),
    observed_at=st.integers(0, 3).map(lambda h: BASE + timedelta(hours=h)),
)
maybe = st.one_of(st.none(), st.floats(-40, 40, allow_nan=False))
values = st.builds(
    ObservationValues,
    temperature_c=maybe,
    wind_gust_ms=maybe,
    description=st.one_of(st.none(), st.sampled_from(["Rain", "Cloudy"])),
    qc=st.sampled_from([(), (("temperature_c", "V"),), (("temperature_c", "C"),)]),
)
records = st.builds(
    ObservationRecord,
    key=keys,
    values=values,
    fetched_at=st.integers(0, 5).map(lambda m: BASE + timedelta(days=1, minutes=m)),
)
batches = st.lists(st.lists(records, max_size=6), max_size=5)


def apply(batch_list: list[list[ObservationRecord]]) -> dict[ObservationKey, StoredObservation]:
    stored: dict[ObservationKey, StoredObservation] = {}
    for batch in batch_list:
        plan = plan_ingest(stored, batch)
        stored = {**stored, **plan.inserts, **plan.updates}
    return stored


def final_records(stored: dict[ObservationKey, StoredObservation]) -> dict[ObservationKey, object]:
    return {k: v.record for k, v in stored.items()}


@given(batches, st.randoms())
def test_ingest_order_does_not_change_the_final_stored_set(batch_list, rnd) -> None:  # type: ignore[no-untyped-def]
    shuffled = [list(b) for b in batch_list]
    rnd.shuffle(shuffled)
    for batch in shuffled:
        rnd.shuffle(batch)
    assert final_records(apply(batch_list)) == final_records(apply(shuffled))


@given(batches)
def test_reingesting_everything_changes_nothing(batch_list: list[list[ObservationRecord]]) -> None:
    stored = apply(batch_list)
    again = plan_ingest(stored, [r for b in batch_list for r in b])
    assert (again.inserted, again.updated, again.touched) == (0, 0, 0)
    assert again.inserts == {} and again.updates == {}


@given(batches)
def test_the_greatest_record_per_key_wins_and_revisions_are_positive(batch_list) -> None:  # type: ignore[no-untyped-def]
    stored = apply(batch_list)
    flat = [r for b in batch_list for r in b]
    assert set(stored) == {r.key for r in flat}
    for key, row in stored.items():
        best = max(
            (r for r in flat if r.key == key), key=lambda r: (r.fetched_at, sort_key(r.values))
        )
        assert row.record == best
        assert 1 <= row.revision <= sum(1 for r in flat if r.key == key)


KEY = ObservationKey("nws:K0S9", "K0S9", BASE)
V1 = ObservationValues(temperature_c=8.0)
V2 = ObservationValues(temperature_c=7.5)


def rec(v: ObservationValues, minute: int) -> ObservationRecord:
    return ObservationRecord(KEY, v, BASE + timedelta(minutes=minute))


def test_resolve_cases() -> None:
    first, change = resolve(None, rec(V1, 0))
    assert (first.revision, change) == (1, Change.INSERTED)
    assert resolve(first, rec(V1, 0)) == (first, Change.UNCHANGED)
    assert resolve(first, rec(V2, -1)) == (first, Change.UNCHANGED)
    touched, change = resolve(first, rec(V1, 5))
    assert (touched.revision, touched.record.fetched_at.minute, change) == (1, 5, Change.TOUCHED)
    updated, change = resolve(first, rec(V2, 5))
    assert (updated.revision, updated.record.values, change) == (2, V2, Change.UPDATED)


def test_plan_counts_inserts_updates_and_touches() -> None:
    other = ObservationKey("nws:KNUW", "KNUW", BASE)
    existing = {KEY: StoredObservation(rec(V1, 0), 1)}
    plan = plan_ingest(existing, [rec(V2, 5), ObservationRecord(other, V1, BASE)])
    assert (plan.inserted, plan.updated, plan.touched) == (1, 1, 0)
    assert plan.updates[KEY].revision == 2 and plan.inserts[other].revision == 1
    touch = plan_ingest(existing, [rec(V1, 9)])
    assert (touch.inserted, touch.updated, touch.touched) == (0, 0, 1)
    assert touch.updates[KEY].record.fetched_at == BASE + timedelta(minutes=9)


def test_new_key_seen_twice_in_one_batch_is_one_insert() -> None:
    plan = plan_ingest({}, [rec(V1, 0), rec(V2, 5)])
    assert (plan.inserted, plan.updated) == (1, 0)
    assert plan.inserts[KEY].record.values == V2 and plan.inserts[KEY].revision == 2


def test_sort_key_orders_missing_before_present() -> None:
    assert sort_key(ObservationValues()) < sort_key(ObservationValues(temperature_c=-50.0))
    assert sort_key(ObservationValues(temperature_c=0.0)) > sort_key(ObservationValues())
    assert sort_key(ObservationValues(description="")) > sort_key(ObservationValues())
    assert sort_key(V1) > sort_key(V2)
    assert sort_key(ObservationValues(description="Rain")) > sort_key(
        ObservationValues(description="Cloudy")
    )
    assert sort_key(ObservationValues(qc=(("a", "V"),))) > sort_key(ObservationValues())
    assert sort_key(ObservationValues(temperature_c=0.0)) < sort_key(
        ObservationValues(temperature_c=0.5)
    )
