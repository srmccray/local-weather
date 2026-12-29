"""US-0015 scenarios: air-quality sources through collect(), the owner route and air.json."""

from __future__ import annotations

import asyncio
import gzip
import json
import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from core.settings import Settings
from ingestion.archive import archive_from_url
from ingestion.collector import CollectSummary, collect
from ingestion.publish import sink_from_url
from ingestion.scheduler_policy import sources_for
from observations.store import ObservationStore
from providers.air_quality import FixtureTransport
from tests.identity_sandbox import signed_in_client

scenarios("air_quality.feature")

#: 40 minutes after the recorded AirNow hour (11:00 PST = 19:00Z).
RUN_AT = datetime(2026, 12, 25, 19, 40, tzinfo=UTC)
KEY = "test-airnow-key-5f2c9e"
AIR_SOURCES = {"open-meteo-air", "airnow"}


class AirTransport(FixtureTransport):
    """The recorded fakes, with the CAMS hour at 19:00Z set to ``aqi`` or AirNow failing."""

    def __init__(self, aqi: int | None = None, airnow_status: int = 200) -> None:
        super().__init__()
        self.aqi, self.airnow_status = aqi, airnow_status

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if "airnow" in request.url.path and self.airnow_status != 200:
            self.requests.append(request)
            return httpx.Response(self.airnow_status, text="boom", request=request)
        response = await super().handle_async_request(request)
        if self.aqi is None or not request.url.path.endswith("/v1/air-quality"):
            return response
        payload = json.loads(response.content)
        hour = payload["hourly"]["time"].index("2026-12-25T19:00")
        payload["hourly"]["us_aqi"][hour] = self.aqi
        return httpx.Response(200, json=payload, request=request)


def new_world(database_url: str, tmp_path: Path, key: str = "", **transport: Any) -> dict[str, Any]:
    settings = Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=database_url,
        archive_url=f"file://{tmp_path / 'archive'}",
        airnow_api_key=key,
    )
    return {
        "settings": settings,
        "site": tmp_path / "site" / "data",
        "transport": AirTransport(**transport),
        "archive": tmp_path / "archive",
    }


def run(world: dict[str, Any], at: datetime = RUN_AT) -> CollectSummary:
    settings: Settings = world["settings"]
    sources = tuple(s for s in sources_for(settings) if s.name in AIR_SOURCES)

    async def go() -> CollectSummary:
        store = ObservationStore.from_url(settings.database_url, clock=lambda: at)
        try:
            return await collect(
                settings,
                store=store,
                archive=archive_from_url(settings.archive_url),
                clock=lambda: at,
                sources=sources,
                read_models=sink_from_url(f"file://{world['site']}"),
                transports={"air": world["transport"]},
            )
        finally:
            await store.dispose()

    return asyncio.run(go())


def get(world: dict[str, Any], path: str) -> Any:
    with signed_in_client(world["settings"], clock=lambda: RUN_AT) as client:
        response = client.get(path)
    assert response.status_code == 200, response.text
    return response.json()


@given(parsers.parse("an Open-Meteo fixture with US AQI {aqi:d}"), target_fixture="world")
def aqi_world(database_url: str, tmp_path: Path, aqi: int) -> dict[str, Any]:
    return new_world(database_url, tmp_path, aqi=aqi)


@given("no AirNow key configured", target_fixture="world")
def keyless(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return new_world(database_url, tmp_path)


@given(
    "an AirNow key and the recorded AirNow fixture observed within the last hour",
    target_fixture="world",
)
@given("an AirNow key", target_fixture="world")
def keyed(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return new_world(database_url, tmp_path, key=KEY)


@when("the owner calls `GET /api/v1/air-quality`")
def call(world: dict[str, Any]) -> None:
    world["summary"] = run(world)
    world["response"] = get(world, "/api/v1/air-quality")


@when("the collector runs")
def collect_once(world: dict[str, Any]) -> None:
    world["summary"] = run(world)


@when("the collector runs and archives the payloads")
def collect_with_logs(world: dict[str, Any], caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    world["summary"] = run(world)
    # A failing AirNow call: httpx's error message carries the full URL, key included.
    world["transport"] = AirTransport(airnow_status=500)
    world["failed"] = run(world, RUN_AT + timedelta(hours=1))
    world["logs"] = caplog.text


@then(parsers.parse("the category is `{name}` with colour `{color}`"))
def check_category(world: dict[str, Any], name: str, color: str) -> None:
    current = world["response"]["current"]
    assert (current["aqi"], current["category"], current["color"]) == (151, name, color)
    assert current["kind"] == "modelled" and current["source"] == "open-meteo-air"
    air = json.loads((world["site"] / "air.json").read_text())
    assert air["current"]["category"] == name and air["location"]["label"] == "Greenbank, WA"
    assert len(air["hourly"]) == 24


@then("only Open-Meteo is collected, the run succeeds, and freshness lists no `airnow` source")
def check_optional(world: dict[str, Any]) -> None:
    summary: CollectSummary = world["summary"]
    assert [(o.source, o.status) for o in summary.outcomes] == [("open-meteo-air", "ok")]
    assert summary.ok
    assert not any("airnow" in r.url.host for r in world["transport"].requests)
    names = {entry["source"] for entry in get(world, "/api/v1/freshness")}
    assert "open-meteo-air" in names and "airnow" not in names


@then(
    "`current.kind` is `observed`, `current.aqi` is the highest pollutant AQI, "
    "and `dominant` names that pollutant"
)
def check_observed(world: dict[str, Any]) -> None:
    body = world["response"]
    current, pollutants = body["current"], body["pollutants"]
    assert current["kind"] == "observed" and current["source"] == "airnow"
    assert current["aqi"] == max(p["aqi"] for p in pollutants) == 31
    assert current["dominant"] == "OZONE" == pollutants[0]["parameter"]
    assert current["time"].startswith("2026-12-25T19:00")
    assert {p["parameter"] for p in pollutants} == {"PM2.5", "OZONE", "PM10"}


@then("neither the archived batch nor the log output contains the key")
def check_key(world: dict[str, Any]) -> None:
    archived = [gzip.decompress(p.read_bytes()).decode() for p in world["archive"].rglob("*.gz")]
    assert any("airnowapi" in a or "/airnow/" in a for a in archived)
    assert all(KEY not in a for a in archived)
    assert KEY not in world["logs"]
    failed = world["failed"]
    airnow = next(o for o in failed.outcomes if o.source == "airnow")
    # The error is the exception type and status only, so the key cannot be in it (TASK-0108).
    assert airnow.status == "failed" and airnow.error == "HTTPStatusError 500"
    assert KEY not in json.dumps(failed.as_dict())
    freshness = get(world, "/api/v1/freshness")
    assert KEY not in json.dumps(freshness)
