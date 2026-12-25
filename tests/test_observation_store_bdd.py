"""US-0010 scenarios through ObservationStore and GET /api/v1/observations."""

from __future__ import annotations

import asyncio
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

from fastapi.testclient import TestClient
from pytest_bdd import given, scenarios, then, when

from composition.app import create_app
from core.settings import Settings
from ingestion.observation_mapping import to_record
from observations.aggregate import ObservationRecord
from observations.store import IngestResult, ObservationStore
from providers.nws import build_nws_adapter

scenarios("observation_store.feature")

FETCHED = datetime(2026, 12, 24, 21, 40, tzinfo=UTC)


def run(coro: Any) -> Any:
    return asyncio.run(coro)


async def fixture_records() -> list[ObservationRecord]:
    async with build_nws_adapter(Settings(provider_mode="fixtures", _env_file=None)) as nws:
        observations = [await nws.latest_observation(s) for s in ("K0S9", "KNUW")]
    return [to_record(o, FETCHED) for o in observations]


async def ingest(url: str, records: list[ObservationRecord]) -> IngestResult:
    store = ObservationStore.from_url(url)
    try:
        return await store.record_observations("nws", records)
    finally:
        await store.dispose()


async def snapshot(url: str) -> tuple[int, list[Any], list[Any]]:
    store = ObservationStore.from_url(url)
    try:
        since = datetime(2026, 1, 1, tzinfo=UTC)
        return (
            await store.count(),
            await store.recent_runs(),
            list(await store.observations_since("K0S9", since)),
        )
    finally:
        await store.dispose()


@given("observations already recorded from a fixture", target_fixture="records")
@given("a recorded observation", target_fixture="records")
def recorded(database_url: str) -> list[ObservationRecord]:
    records = run(fixture_records())
    first = run(ingest(database_url, records))
    assert (first.inserted, first.updated) == (2, 0)
    return records


@when("the same payload is ingested again", target_fixture="result")
def reingest(database_url: str, records: list[ObservationRecord]) -> IngestResult:
    return run(ingest(database_url, records))


@then("the row count is unchanged and the run ledger records 0 inserted, 0 updated")
def check_idempotent(database_url: str, result: IngestResult) -> None:
    count, runs, _ = run(snapshot(database_url))
    assert count == 2
    assert (result.inserted, result.updated, result.touched) == (0, 0, 0)
    latest = runs[0]
    assert (latest.id, latest.provider, latest.status) == (result.run_id, "nws", "succeeded")
    assert (latest.rows_inserted, latest.rows_updated) == (0, 0)
    assert latest.finished_at >= latest.started_at


@when("a payload for the same key arrives with a different QC'd temperature")
def corrected(database_url: str, records: list[ObservationRecord]) -> None:
    k0s9 = next(r for r in records if r.key.station == "K0S9")
    fixed = replace(
        k0s9,
        values=replace(k0s9.values, temperature_c=7.5),
        fetched_at=FETCHED.replace(hour=22),
    )
    result = run(ingest(database_url, [fixed]))
    assert (result.inserted, result.updated) == (0, 1)


@then("one row remains with the new value and revision = 2")
def check_corrected(database_url: str) -> None:
    count, _, k0s9 = run(snapshot(database_url))
    assert count == 2
    [row] = k0s9
    assert (row.record.values.temperature_c, row.revision) == (7.5, 2)


@when("an anonymous client calls GET /api/v1/observations for K0S9", target_fixture="body")
def call_api(database_url: str) -> list[dict[str, Any]]:
    settings = Settings(database_url=database_url, _env_file=None)
    with TestClient(create_app(settings)) as client:
        response = client.get(
            "/api/v1/observations", params={"station": "K0S9", "since": "2026-12-24T00:00:00Z"}
        )
        assert client.get("/api/v1/observations", params={"station": "bad!"}).status_code == 422
    assert response.status_code == 200
    return response.json()


@then("the response lists it in SI units with UTC timestamps")
def check_api(body: list[dict[str, Any]]) -> None:
    [row] = body
    assert row["source"] == "nws:K0S9"
    assert row["observed_at"] == "2026-12-24T21:35:00Z"
    assert row["temperature_c"] == 8.0
    assert row["wind_gust_ms"] is None
    assert row["qc"]["temperature_c"] == "V"
    assert row["revision"] == 1
