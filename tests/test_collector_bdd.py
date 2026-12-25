"""TASK-0011 scenarios through the collector's public entry point and the HTTP API."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from pytest_bdd import given, scenarios, then, when

from core.settings import Settings
from ingestion.archive import archive_from_url
from ingestion.collector import STATIONS, CollectSummary, SourceOutcome, collect
from observations.store import ObservationStore
from providers.nws import FixtureTransport
from tests.identity_sandbox import signed_in_client

scenarios("collector.feature")

DAY = datetime(2026, 12, 25, tzinfo=UTC)


def at(hhmm: str) -> datetime:
    hours, minutes = (int(part) for part in hhmm.split(":"))
    return DAY.replace(hour=hours, minute=minutes)


class TimingOutTransport(FixtureTransport):
    """The recorded NWS fake, except the named stations time out."""

    def __init__(self, failing: tuple[str, ...]) -> None:
        super().__init__()
        self.failing = failing

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if any(f"/stations/{station}/" in request.url.path for station in self.failing):
            raise httpx.ReadTimeout("fake timeout", request=request)
        return await super().handle_async_request(request)


@given("a migrated database and an empty archive", target_fixture="world")
def world(database_url: str, tmp_path: Path) -> dict[str, Any]:
    archive_url = f"file://{tmp_path / 'archive'}"
    settings = Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=database_url,
        archive_url=archive_url,
    )
    return {"settings": settings, "archive_url": archive_url, "runs": []}


def run(world: dict[str, Any], hhmm: str, failing: tuple[str, ...] = ()) -> CollectSummary:
    settings: Settings = world["settings"]

    async def go() -> CollectSummary:
        store = ObservationStore.from_url(settings.database_url, clock=lambda: at(hhmm))
        try:
            return await collect(
                settings,
                store=store,
                archive=archive_from_url(world["archive_url"]),
                transport=TimingOutTransport(failing) if failing else None,
                clock=lambda: at(hhmm),
            )
        finally:
            await store.dispose()

    summary = asyncio.run(go())
    world["runs"].append(summary)
    return summary


def stored_stations(world: dict[str, Any]) -> set[str]:
    async def go() -> set[str]:
        store = ObservationStore.from_url(world["settings"].database_url)
        try:
            found = set()
            for station in STATIONS:
                if await store.observations_since(station, at("00:00").replace(day=24)):
                    found.add(station)
            return found
        finally:
            await store.dispose()

    return asyncio.run(go())


def freshness_at(world: dict[str, Any], hhmm: str) -> list[dict[str, Any]]:
    with signed_in_client(world["settings"], clock=lambda: at(hhmm)) as client:
        response = client.get("/api/v1/freshness")
    assert response.status_code == 200
    return [e for e in response.json() if e["source"] == "nws-observations"]


def observations_outcome(summary: CollectSummary) -> SourceOutcome:
    [outcome] = [o for o in summary.outcomes if o.source == "nws-observations"]
    return outcome


@when("the collector runs at 05:00 UTC")
def run_once(world: dict[str, Any]) -> None:
    run(world, "05:00")


@when("the collector runs at 05:00 UTC, again at 05:20 and again at 06:10")
def run_three_times(world: dict[str, Any]) -> None:
    for hhmm in ("05:00", "05:20", "06:10"):
        run(world, hhmm)


@when("the collector runs at 05:00 UTC while station KNUW times out")
def run_with_knuw_down(world: dict[str, Any]) -> None:
    run(world, "05:00", failing=("KNUW",))


@when("the collector runs at 05:00 UTC while every station times out")
def run_with_all_down(world: dict[str, Any]) -> None:
    run(world, "05:00", failing=STATIONS)


@then("all four stations' observations are stored and one nws archive batch exists")
def check_stored(world: dict[str, Any]) -> None:
    [summary] = world["runs"]
    outcome = observations_outcome(summary)
    assert summary.ok and outcome.status == "ok" and outcome.inserted == 30, outcome
    assert stored_stations(world) == set(STATIONS)
    keys = asyncio.run(archive_from_url(world["archive_url"]).list("raw/nws/"))
    assert len(keys) == 1 and keys[0].endswith(".json.gz")


@then("the second run is skipped and the third inserts nothing new")
def check_cadence(world: dict[str, Any]) -> None:
    first, second, third = (summary.outcomes[0] for summary in world["runs"])
    assert first.status == "ok" and first.inserted == 30
    assert second.status == "skipped"
    assert third.status == "ok" and third.inserted == 0 and third.updated == 0


@then("the run is partial, names KNUW, and the other stations are stored")
def check_partial(world: dict[str, Any]) -> None:
    outcome = observations_outcome(world["runs"][0])
    assert outcome.status == "partial" and outcome.failed_stations == ("KNUW",)
    assert outcome.inserted == 24
    assert stored_stations(world) == {"K0S9", "KPAE", "C1035"}
    assert world["runs"][0].as_dict()["status"] == "degraded"


@then("the run is failed and freshness reports never")
def check_failed(world: dict[str, Any]) -> None:
    outcome = observations_outcome(world["runs"][0])
    assert outcome.status == "failed" and outcome.failed_stations == STATIONS
    assert "ReadTimeout" in (outcome.error or "")
    [entry] = freshness_at(world, "05:30")
    assert entry["status"] == "never" and entry["last_success_at"] is None


@then("freshness is fresh at 06:00 and stale at 08:00")
def check_freshness(world: dict[str, Any]) -> None:
    [fresh] = freshness_at(world, "06:00")
    assert fresh["status"] == "fresh" and fresh["source"] == "nws-observations"
    assert fresh["newest_observed_at"].startswith("2026-12-25T04:50")
    assert fresh["last_success_at"].startswith("2026-12-25T05:00")
    [stale] = freshness_at(world, "08:00")
    assert stale["status"] == "stale"
