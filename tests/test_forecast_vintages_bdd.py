"""US-0012 scenarios: NWS gridpoint vintages through collect() and the owner-only routes."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime, timedelta
from importlib.resources import files
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import httpx
from pytest_bdd import given, scenarios, then, when

from core.settings import Settings
from forecasts.store import ForecastStore
from ingestion.archive import archive_from_url
from ingestion.collector import CollectSummary, collect
from ingestion.scheduler_policy import SOURCES
from observations.store import ObservationStore
from providers.nws import FixtureTransport
from tests.identity_sandbox import signed_in_client

scenarios("forecast_vintages.feature")

FIXTURE = json.loads((files("providers") / "fixtures" / "nws" / "gridpoints.json").read_text())
ISSUED = datetime.fromisoformat(FIXTURE["properties"]["updateTime"]).astimezone(UTC)
#: The fixture's grid starts at 12:00Z; read it as of 12:30Z so every hour is upcoming.
READ_AT = datetime(2026, 12, 25, 12, 30, tzinfo=UTC)
FORECAST_ONLY = tuple(s for s in SOURCES if s.name == "nws-forecast")
ZONE = ZoneInfo("America/Los_Angeles")


class GridTransport(FixtureTransport):
    """The recorded NWS fake, serving ``grid`` for the raw gridpoint."""

    def __init__(self, grid: dict[str, Any]) -> None:
        super().__init__()
        self.grid = grid

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/gridpoints/SEW/121,92"):
            return httpx.Response(200, json=self.grid, request=request)
        return await super().handle_async_request(request)


def collect_at(world: dict[str, Any], when: datetime, grid: dict[str, Any]) -> CollectSummary:
    settings: Settings = world["settings"]

    async def go() -> CollectSummary:
        store = ObservationStore.from_url(settings.database_url, clock=lambda: when)
        try:
            return await collect(
                settings,
                store=store,
                archive=archive_from_url(world["archive_url"]),
                transport=GridTransport(grid),
                clock=lambda: when,
                sources=FORECAST_ONLY,
            )
        finally:
            await store.dispose()

    return asyncio.run(go())


def vintage_count(world: dict[str, Any]) -> int:
    async def go() -> int:
        store = ObservationStore.from_url(world["settings"].database_url)
        try:
            return await ForecastStore(store.engine).vintage_count("nws", "gridpoint")
        finally:
            await store.dispose()

    return asyncio.run(go())


def owner_get(world: dict[str, Any], path: str) -> httpx.Response:
    with signed_in_client(world["settings"], clock=lambda: READ_AT) as client:
        return client.get(path)


@given("a stored NWS vintage from the recorded gridpoint", target_fixture="world")
def stored(database_url: str, tmp_path: Path) -> dict[str, Any]:
    archive_url = f"file://{tmp_path / 'archive'}"
    settings = Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=database_url,
        archive_url=archive_url,
    )
    world: dict[str, Any] = {"settings": settings, "archive_url": archive_url}
    first = collect_at(world, ISSUED + timedelta(minutes=5), FIXTURE)
    assert [(o.source, o.status) for o in first.outcomes] == [("nws-forecast", "ok")]
    world["first"] = first
    return world


@when("a gridpoint with a later updateTime is collected an hour later")
def later_issuance(world: dict[str, Any]) -> None:
    later = json.loads(json.dumps(FIXTURE))
    later["properties"]["updateTime"] = (ISSUED + timedelta(hours=1)).isoformat()
    later["properties"]["temperature"]["values"][0]["value"] = 11.5
    world["second"] = collect_at(world, ISSUED + timedelta(hours=1, minutes=5), later)


@when("the same gridpoint is collected an hour later")
def same_issuance(world: dict[str, Any]) -> None:
    world["second"] = collect_at(world, ISSUED + timedelta(hours=1, minutes=5), FIXTURE)


@when("the owner reads the hourly forecast")
def read_hourly(world: dict[str, Any]) -> None:
    world["response"] = owner_get(world, "/api/v1/forecast/hourly?source=nws&hours=168")


@when("the owner reads the daily forecast")
def read_daily(world: dict[str, Any]) -> None:
    world["response"] = owner_get(world, "/api/v1/forecast/daily?source=nws")
    world["hourly"] = owner_get(world, "/api/v1/forecast/hourly?source=nws&hours=168").json()


@then("two vintages exist and the hourly forecast serves the later issuance")
def check_two(world: dict[str, Any]) -> None:
    assert vintage_count(world) == 2
    body = owner_get(world, "/api/v1/forecast/hourly?source=nws").json()
    assert datetime.fromisoformat(body["issued_at"]) == ISSUED + timedelta(hours=1)
    assert body["hours"][0]["temperature_c"] == 11.5 and len(body["hours"]) == 48


@then("still one vintage exists and the forecast source reports 0 inserted")
def check_one(world: dict[str, Any]) -> None:
    assert vintage_count(world) == 1
    [outcome] = world["second"].outcomes
    assert outcome.status == "ok" and outcome.inserted == 0
    assert world["first"].outcomes[0].inserted > 0


@then(
    "wind is in m/s, a 6-hour precipitation total is split over its 6 hours, "
    "and every valid hour appears once"
)
def check_units(world: dict[str, Any]) -> None:
    response = world["response"]
    assert response.status_code == 200
    hours = response.json()["hours"]
    by_time = {datetime.fromisoformat(h["valid_at"]): h for h in hours}
    assert len(by_time) == len(hours)
    props = FIXTURE["properties"]
    wind = props["windSpeed"]["values"][0]
    start = datetime.fromisoformat(wind["validTime"].split("/")[0]).astimezone(UTC)
    assert abs(by_time[start]["wind_speed_ms"] - wind["value"] / 3.6) < 1e-9
    rain = next(v for v in props["quantitativePrecipitation"]["values"] if "PT6H" in v["validTime"])
    rain_start = datetime.fromisoformat(rain["validTime"].split("/")[0]).astimezone(UTC)
    split = [by_time[rain_start + timedelta(hours=n)]["precip_mm"] for n in range(6)]
    assert all(abs(part - rain["value"] / 6) < 1e-9 for part in split)
    assert abs(sum(split) - rain["value"]) < 1e-9


@then("each day's extremes and precipitation total match that America/Los_Angeles day's hours")
def check_daily(world: dict[str, Any]) -> None:
    response = world["response"]
    assert response.status_code == 200
    days = response.json()["days"]
    assert days
    for day in days:
        group = [
            h
            for h in world["hourly"]["hours"]
            if datetime.fromisoformat(h["valid_at"]).astimezone(ZONE).date().isoformat()
            == day["day"]
        ]
        temps = [h["temperature_c"] for h in group if h["temperature_c"] is not None]
        assert day["temperature_min_c"] == min(temps) and day["temperature_max_c"] == max(temps)
        rain = [h["precip_mm"] for h in group if h["precip_mm"] is not None]
        assert abs((day["precip_mm"] or 0) - round(sum(rain), 3)) < 1e-9
