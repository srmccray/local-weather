"""TASK-0049 scenarios: Open-Meteo vintages through collect() and the owner-only routes."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime, timedelta
from importlib.resources import files
from pathlib import Path
from typing import Any

import httpx
from pytest_bdd import given, parsers, scenarios, then, when

from core.settings import Settings
from forecasts.store import ForecastStore
from ingestion.archive import archive_from_url
from ingestion.collector import CollectSummary, collect
from ingestion.scheduler_policy import SOURCES
from observations.store import ObservationStore
from providers.open_meteo import MODELS, FixtureTransport
from tests.identity_sandbox import signed_in_client

scenarios("open_meteo_vintages.feature")

FIXTURE = json.loads((files("providers") / "fixtures" / "open_meteo" / "forecast.json").read_text())
#: The fixture starts at 00:00Z; collect at 00:20Z and read at 00:30Z.
COLLECTED_AT = datetime(2026, 12, 25, 0, 20, tzinfo=UTC)
READ_AT = COLLECTED_AT + timedelta(minutes=10)
OPEN_METEO_ONLY = tuple(s for s in SOURCES if s.name == "open-meteo")
#: Clearly fake precise coordinates: they must never reach the request.
PRECISE = {"home_lat": 48.012345, "home_lon": -122.543210}


def new_world(database_url: str, tmp_path: Path, **overrides: Any) -> dict[str, Any]:
    archive_url = f"file://{tmp_path / 'archive'}"
    settings = Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=database_url,
        archive_url=archive_url,
        **overrides,
    )
    return {"settings": settings, "archive_url": archive_url, "transport": FixtureTransport()}


def collect_at(world: dict[str, Any], when: datetime) -> CollectSummary:
    settings: Settings = world["settings"]

    async def go() -> CollectSummary:
        store = ObservationStore.from_url(settings.database_url, clock=lambda: when)
        try:
            return await collect(
                settings,
                store=store,
                archive=archive_from_url(world["archive_url"]),
                clock=lambda: when,
                sources=OPEN_METEO_ONLY,
                open_meteo_transport=world["transport"],
            )
        finally:
            await store.dispose()

    summary = asyncio.run(go())
    [outcome] = summary.outcomes
    assert outcome.status == "ok", outcome
    world.setdefault("runs", []).append(summary)
    return summary


def counts(world: dict[str, Any]) -> dict[str, int]:
    async def go() -> dict[str, int]:
        store = ObservationStore.from_url(world["settings"].database_url)
        try:
            forecasts = ForecastStore(store.engine)
            return {m: await forecasts.vintage_count("open-meteo", m) for m in MODELS}
        finally:
            await store.dispose()

    return asyncio.run(go())


def owner_get(world: dict[str, Any], path: str) -> httpx.Response:
    with signed_in_client(world["settings"], clock=lambda: READ_AT) as client:
        return client.get(path)


@given("the recorded Open-Meteo fixture", target_fixture="world")
def recorded(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return new_world(database_url, tmp_path)


@given("the open-meteo source was collected from the fixture", target_fixture="world")
def collected(database_url: str, tmp_path: Path) -> dict[str, Any]:
    world = new_world(database_url, tmp_path)
    collect_at(world, COLLECTED_AT)
    return world


@given("precise home coordinates are configured", target_fixture="world")
def precise(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return new_world(database_url, tmp_path, **PRECISE)


@when("the open-meteo source is collected")
def collect_once(world: dict[str, Any]) -> None:
    collect_at(world, COLLECTED_AT)


@when("it is collected again 3 hours later with the same payload")
def collect_again(world: dict[str, Any]) -> None:
    world["second"] = collect_at(world, COLLECTED_AT + timedelta(hours=3))


@when(parsers.parse('the owner asks for model "{model}"'))
def ask_model(world: dict[str, Any], model: str) -> None:
    world["response"] = owner_get(world, f"/api/v1/forecast/hourly?source=open-meteo&model={model}")


@then(
    "four vintages exist, HRRR and HRDPS stop where their values end, "
    "and the ECMWF hourly forecast serves 168 hours"
)
def check_four(world: dict[str, Any]) -> None:
    assert counts(world) == dict.fromkeys(MODELS, 1)
    times = FIXTURE["hourly"]["time"]
    for model in ("gfs_hrrr", "gem_hrdps_continental"):
        column = FIXTURE["hourly"][f"temperature_2m_{model}"]
        last = max(i for i, v in enumerate(column) if v is not None)
        body = owner_get(
            world, f"/api/v1/forecast/hourly?source=open-meteo&model={model}&hours=168"
        ).json()
        assert body["hours"][-1]["valid_at"].startswith(times[last])
        assert len(body["hours"]) < 168
    ecmwf = owner_get(
        world, "/api/v1/forecast/hourly?source=open-meteo&model=ecmwf_ifs025&hours=168"
    )
    assert ecmwf.status_code == 200 and len(ecmwf.json()["hours"]) == 168
    default = owner_get(world, "/api/v1/forecast/hourly?source=open-meteo").json()
    assert default["model"] == "best_match"
    assert datetime.fromisoformat(default["issued_at"]) == COLLECTED_AT.replace(minute=0)


@then("each model still has one vintage")
def check_unchanged(world: dict[str, Any]) -> None:
    assert counts(world) == dict.fromkeys(MODELS, 1)
    [outcome] = world["second"].outcomes
    assert outcome.inserted == 0


@then("the request's latitude and longitude are 48.09 and -122.58")
def check_town(world: dict[str, Any]) -> None:
    [request] = world["transport"].requests
    assert request.url.params["latitude"] == "48.09"
    assert request.url.params["longitude"] == "-122.58"
    assert "48.0123" not in str(request.url) and "122.5432" not in str(request.url)


@then("the API answers 422")
def check_422(world: dict[str, Any]) -> None:
    assert world["response"].status_code == 422
