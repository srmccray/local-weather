"""US-0024 scenarios: marine sources through collect(), GET /api/v1/marine and marine.json."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime, timedelta
from importlib.resources import files
from pathlib import Path
from typing import Any

import httpx
from pytest_bdd import given, scenarios, then, when

from core.settings import Settings
from ingestion.archive import archive_from_url
from ingestion.collector import CollectSummary, collect
from ingestion.publish import sink_from_url
from ingestion.scheduler_policy import SOURCES
from observations.store import ObservationStore
from providers.nws import FixtureTransport
from tests.identity_sandbox import signed_in_client

scenarios("marine.feature")

NWS = files("providers") / "fixtures" / "nws"
#: Mid-afternoon on the recorded day: the zone text was issued at 20:48Z.
RUN_AT = datetime(2026, 12, 25, 21, 10, tzinfo=UTC)
MARINE_ONLY = tuple(s for s in SOURCES if s.name in {"nws-marine", "open-meteo-marine"})
WITH_ALERTS = tuple(s for s in SOURCES if s.name == "nws-alerts") + MARINE_ONLY


def recorded(zone: str) -> dict[str, Any]:
    return dict(json.loads((NWS / f"marine_{zone}.json").read_text()))


class FailingZone(FixtureTransport):
    """The recorded NWS fake, with one zone forecast answering 500."""

    def __init__(self, zone: str) -> None:
        super().__init__()
        self.zone = zone

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(f"/zones/forecast/{self.zone}/forecast"):
            return httpx.Response(500, json={"title": "Unexpected Problem"}, request=request)
        return await super().handle_async_request(request)


def advisory(alert_id: str, event: str, zones: list[str]) -> dict[str, Any]:
    zone_urls = [f"https://api.weather.gov/zones/forecast/{z}" for z in zones]
    return {
        "id": alert_id,
        "type": "Feature",
        "properties": {
            "id": alert_id,
            "areaDesc": "Northern Inland Waters Including The San Juan Islands",
            "affectedZones": zone_urls,
            "geocode": {"UGC": zones},
            "references": [],
            "sent": "2026-12-25T12:48:00-08:00",
            "effective": "2026-12-25T12:48:00-08:00",
            "onset": "2026-12-25T12:48:00-08:00",
            "expires": "2026-12-26T04:00:00-08:00",
            "ends": "2026-12-26T16:00:00-08:00",
            "status": "Actual",
            "messageType": "Alert",
            "category": "Met",
            "severity": "Minor",
            "certainty": "Likely",
            "urgency": "Expected",
            "event": event,
            "headline": f"{event} issued December 25 at 12:48PM PST until December 26",
            "description": "* WHAT...Southeast winds 25 to 35 kt.",
            "instruction": "Inexperienced mariners should avoid navigating.",
        },
    }


class MarineAlerts(FixtureTransport):
    """The recorded NWS fake whose alert feed holds a Small Craft Advisory and a land alert."""

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/alerts/active"):
            body = {
                "type": "FeatureCollection",
                "features": [
                    advisory("urn:oid:sca", "Small Craft Advisory", ["PZZ133"]),
                    advisory("urn:oid:wind", "Wind Advisory", ["WAZ333"]),
                ],
            }
            return httpx.Response(200, json=body, request=request)
        return await super().handle_async_request(request)


def new_world(database_url: str, tmp_path: Path) -> dict[str, Any]:
    settings = Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=database_url,
        archive_url=f"file://{tmp_path / 'archive'}",
    )
    return {
        "settings": settings,
        "site": tmp_path / "site" / "data",
        "nws": None,
        "sources": MARINE_ONLY,
    }


def run(world: dict[str, Any]) -> CollectSummary:
    settings: Settings = world["settings"]

    async def go() -> CollectSummary:
        store = ObservationStore.from_url(settings.database_url, clock=lambda: RUN_AT)
        try:
            return await collect(
                settings,
                store=store,
                archive=archive_from_url(settings.archive_url),
                clock=lambda: RUN_AT,
                sources=world["sources"],
                read_models=sink_from_url(f"file://{world['site']}"),
                transports={"nws": world["nws"]} if world["nws"] else None,
            )
        finally:
            await store.dispose()

    return asyncio.run(go())


def marine_api(world: dict[str, Any]) -> dict[str, Any]:
    with signed_in_client(world["settings"], clock=lambda: RUN_AT) as client:
        response = client.get("/api/v1/marine")
    assert response.status_code == 200, response.text
    return dict(response.json())


def marine_json(world: dict[str, Any]) -> dict[str, Any]:
    return dict(json.loads((world["site"] / "marine.json").read_text()))


@given("recorded `PZZ133` and `PZZ134` zone forecasts", target_fixture="world")
@given("the recorded Open-Meteo marine response", target_fixture="world")
def recorded_world(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return new_world(database_url, tmp_path)


@given("an active Small Craft Advisory for PZZ133 in the alert feed", target_fixture="world")
def advisory_world(database_url: str, tmp_path: Path) -> dict[str, Any]:
    world = new_world(database_url, tmp_path)
    world["nws"], world["sources"] = MarineAlerts(), WITH_ALERTS
    return world


@given("PZZ134 answers 500", target_fixture="world")
def failing_world(database_url: str, tmp_path: Path) -> dict[str, Any]:
    world = new_world(database_url, tmp_path)
    world["nws"] = FailingZone("PZZ134")
    return world


@when("a client calls `GET /api/v1/marine`")
def call(world: dict[str, Any]) -> None:
    run(world)
    world["response"] = marine_api(world)


@when("the marine read model is published")
@when("`nws-marine` runs")
def publish(world: dict[str, Any]) -> None:
    world["summary"] = run(world)


@then(
    "each zone has its periods in order with the text, the parsed wind and waves, and the zone name"
)
def check_zones(world: dict[str, Any]) -> None:
    body = world["response"]
    assert [z["zone"] for z in body["zones"]] == ["PZZ133", "PZZ134"]
    east, west = body["zones"]
    assert east["name"] == "Northern Inland Waters (Saratoga Passage)"
    assert west["name"] == "Admiralty Inlet"
    for zone in body["zones"]:
        payload = recorded(zone["zone"])
        assert [(p["number"], p["name"], p["text"]) for p in zone["periods"]] == [
            (p["number"], p["name"], p["detailedForecast"]) for p in payload["periods"]
        ]
        assert zone["issued_at"] == "2026-12-25T20:48:00Z"
    tonight = east["periods"][0]
    assert tonight["wind"] == {
        "direction": "SE",
        "min_kt": 10,
        "max_kt": 15,
        "gust_kt": None,
        "min_ms": 5.14,
        "max_ms": 7.72,
        "gust_ms": None,
    }
    assert tonight["waves"] == {"min_ft": 0, "max_ft": 2, "min_m": 0.0, "max_m": 0.61}
    saturday = west["periods"][1]
    assert saturday["wind"]["gust_kt"] == 45 and saturday["waves"]["max_ft"] == 4
    # The read model carries the same zones.
    assert marine_json(world)["zones"] == json.loads(
        json.dumps(body["zones"]).replace('Z"', '+00:00"')
    )


@then("`marine.json` and `GET /api/v1/marine` carry the advisory and no land-only alert")
def check_advisory(world: dict[str, Any]) -> None:
    published = marine_json(world)["alerts"]
    assert [a["event"] for a in published] == ["Small Craft Advisory"]
    assert published[0]["headline"].startswith("Small Craft Advisory issued December 25")
    assert [a["event"] for a in marine_api(world)["alerts"]] == ["Small Craft Advisory"]


@then("`marine.json` has 24 upcoming hours of wave height and sea temperature marked `model`")
def check_hours(world: dict[str, Any]) -> None:
    hours = marine_json(world)["hours"]
    assert len(hours) == 24
    times = [datetime.fromisoformat(h["time"]) for h in hours]
    assert times[0] == RUN_AT.replace(minute=0)
    assert times == [times[0] + timedelta(hours=i) for i in range(24)]
    assert all(h["kind"] == "model" for h in hours)
    assert all(h["wave_height_m"] is not None and h["sst_c"] is not None for h in hours)
    assert [o.status for o in world["summary"].outcomes] == ["ok", "ok"]


@then("the run is partial and PZZ133's forecast is stored")
def check_partial(world: dict[str, Any]) -> None:
    [text] = [o for o in world["summary"].outcomes if o.source == "nws-marine"]
    assert text.status == "partial" and text.failed_stations == ("PZZ134",)
    assert text.error is not None and text.error.startswith("PZZ134: HTTPStatusError")
    east, west = marine_api(world)["zones"]
    assert len(east["periods"]) == len(recorded("PZZ133")["periods"])
    assert west["periods"] == [] and west["issued_at"] is None
    assert [e["source"] for e in marine_json(world)["sources"] if e["source"] == "nws-marine"]
