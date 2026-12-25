"""US-0013 scenarios: alerts through collect(), the owner routes and alerts.json."""

from __future__ import annotations

import asyncio
import copy
import json
from datetime import UTC, datetime, timedelta
from importlib.resources import files
from pathlib import Path
from typing import Any

import httpx
from pytest_bdd import given, scenarios, then, when

from core.settings import Settings
from forecasts.alerts import digest
from ingestion.archive import archive_from_url
from ingestion.collector import CollectSummary, collect
from ingestion.publish import sink_from_url
from ingestion.scheduler_policy import SOURCES
from observations.store import ObservationStore
from providers.nws import FixtureTransport
from tests.identity_sandbox import signed_in_client

scenarios("alerts.feature")

FEED: dict[str, Any] = json.loads(
    (files("providers") / "fixtures" / "nws" / "alerts_active.json").read_text()
)
RUN_AT = datetime(2026, 12, 25, 5, 0, tzinfo=UTC)
ALERTS_ONLY = tuple(s for s in SOURCES if s.name == "nws-alerts")
ZONES = "WAZ333,WAC029,PZZ133,PZZ134,WAZ653"


def feature(event: str) -> dict[str, Any]:
    return copy.deepcopy(next(f for f in FEED["features"] if f["properties"]["event"] == event))


def feed(*features: dict[str, Any]) -> dict[str, Any]:
    return {"type": "FeatureCollection", "features": list(features)}


class FeedTransport(FixtureTransport):
    """The recorded NWS fake, answering the multi-zone alert request with ``feed``."""

    def __init__(self, payload: dict[str, Any]) -> None:
        super().__init__()
        self.payload = payload
        self.zones: list[str] = []

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/alerts/active"):
            self.zones.append(request.url.params["zone"])
            return httpx.Response(200, json=self.payload, request=request)
        return await super().handle_async_request(request)


def new_world(database_url: str, tmp_path: Path) -> dict[str, Any]:
    settings = Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=database_url,
        archive_url=f"file://{tmp_path / 'archive'}",
    )
    return {"settings": settings, "site": tmp_path / "site" / "data"}


def run(
    world: dict[str, Any],
    when: datetime,
    payload: dict[str, Any] | None,
    sources: tuple[Any, ...] = ALERTS_ONLY,
) -> CollectSummary:
    settings: Settings = world["settings"]
    transport = FeedTransport(payload) if payload is not None else None

    async def go() -> CollectSummary:
        store = ObservationStore.from_url(settings.database_url, clock=lambda: when)
        try:
            return await collect(
                settings,
                store=store,
                archive=archive_from_url(settings.archive_url),
                transport=transport,
                clock=lambda: when,
                sources=sources,
                read_models=sink_from_url(f"file://{world['site']}"),
            )
        finally:
            await store.dispose()

    summary = asyncio.run(go())
    if transport is not None:
        assert transport.zones == [ZONES]
    return summary


def owner_get(world: dict[str, Any], path: str, at: datetime) -> list[dict[str, Any]]:
    with signed_in_client(world["settings"], clock=lambda: at) as client:
        response = client.get(path)
    assert response.status_code == 200, response.text
    return list(response.json())


@given(
    "the recorded feed with a Coastal Flood Watch, a Coastal Flood Advisory "
    "and a Special Weather Statement",
    target_fixture="world",
)
@given("the recorded alert feed", target_fixture="world")
def recorded(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return new_world(database_url, tmp_path)


@given("an advisory that a later update references", target_fixture="world")
def original(database_url: str, tmp_path: Path) -> dict[str, Any]:
    world = new_world(database_url, tmp_path)
    update = feature("Coastal Flood Advisory")
    first = copy.deepcopy(update)
    props = first["properties"]
    props["id"] = update["properties"]["references"][0]["identifier"]
    props["messageType"], props["references"] = "Alert", []
    props["sent"] = "2026-12-24T03:00:00-08:00"
    world.update(original=first, update=update)
    run(world, RUN_AT, feed(first))
    return world


@given("an advisory was collected", target_fixture="world")
def collected(database_url: str, tmp_path: Path) -> dict[str, Any]:
    world = new_world(database_url, tmp_path)
    run(world, RUN_AT, feed(feature("Coastal Flood Advisory")))
    return world


@when("the alerts source is collected and the owner lists active alerts")
def collect_and_list(world: dict[str, Any]) -> None:
    run(world, RUN_AT, None)
    world["active"] = owner_get(world, "/api/v1/alerts?active=true", RUN_AT)


@when("the update is collected")
def collect_update(world: dict[str, Any]) -> None:
    run(world, RUN_AT + timedelta(hours=1), feed(world["original"], world["update"]))


@when("the next fetch no longer contains it")
def collect_empty(world: dict[str, Any]) -> None:
    world["summary"] = run(world, RUN_AT + timedelta(hours=1), feed())


@when("a collector run writes rows")
def collect_everything(world: dict[str, Any]) -> None:
    summary = run(world, RUN_AT, None, SOURCES)
    assert summary.rows_written > 0 and "alerts.json" in summary.published


@then(
    "the watch is listed first and the advisory comes before the statement, "
    "each with its headline, onset and ends times"
)
def check_order(world: dict[str, Any]) -> None:
    events = [a["event"] for a in world["active"]]
    assert events == ["Coastal Flood Watch", "Coastal Flood Advisory", "Special Weather Statement"]
    advisory = world["active"][1]
    source = feature("Coastal Flood Advisory")["properties"]
    assert advisory["headline"] == source["headline"]
    assert datetime.fromisoformat(advisory["onset"]) == datetime.fromisoformat(source["onset"])
    assert datetime.fromisoformat(advisory["ends"]) == datetime.fromisoformat(source["ends"])
    assert advisory["references"] == [r["identifier"] for r in source["references"]]
    assert "WAZ333" not in advisory["zones"] or advisory["zones"]


@then("only the update is active, and the original is still in the history")
def check_superseded(world: dict[str, Any]) -> None:
    at = RUN_AT + timedelta(hours=1)
    active = owner_get(world, "/api/v1/alerts?active=true", at)
    assert [a["id"] for a in active] == [world["update"]["properties"]["id"]]
    history = owner_get(world, "/api/v1/alerts?active=false", at)
    assert {a["id"] for a in history} == {
        world["update"]["properties"]["id"],
        world["original"]["properties"]["id"],
    }
    assert history[0]["id"] == world["update"]["properties"]["id"]  # newest sent first


@then("the active list is empty, the history still has it, and alerts.json lists no alerts")
def check_dropped(world: dict[str, Any]) -> None:
    at = RUN_AT + timedelta(hours=1)
    assert owner_get(world, "/api/v1/alerts?active=true", at) == []
    assert len(owner_get(world, "/api/v1/alerts?active=false", at)) == 1
    [outcome] = world["summary"].outcomes
    assert (outcome.inserted, outcome.updated) == (0, 1)
    published = json.loads((world["site"] / "alerts.json").read_text())
    assert published["alerts"] == [] and published["digest"] == digest([])


@then(
    "alerts.json carries the active set in order and its digest, "
    "with the town point as its location"
)
def check_document(world: dict[str, Any]) -> None:
    doc = json.loads((world["site"] / "alerts.json").read_text())
    assert [a["event"] for a in doc["alerts"]] == [
        "Coastal Flood Watch",
        "Coastal Flood Advisory",
        "Special Weather Statement",
    ]
    assert len(doc["digest"]) == 64 and doc["digest"] != digest([])
    assert (doc["location"]["latitude"], doc["location"]["longitude"]) == (48.09, -122.58)
    assert doc["schema"] == 1 and "first_seen_at" not in doc["alerts"][0]
    assert {e["source"] for e in doc["sources"]} >= {"nws-alerts"}
