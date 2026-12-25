"""US-0019 scenarios: NWS 12-hour periods collected and paired into daily.json."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
from pytest_bdd import given, scenarios, then, when

from forecasts.periods import ICONS
from ingestion.archive import archive_from_url
from ingestion.collector import CollectSummary, collect
from ingestion.forecast_collection import NWS_FORECAST
from observations.store import ObservationStore
from providers.nws import FixtureTransport
from tests.test_read_models_bdd import RUN_AT, document, new_world

scenarios("forecast_outlook.feature")


class NoForecast(httpx.AsyncBaseTransport):
    """The recorded NWS API, except that `/forecast` answers 500."""

    def __init__(self) -> None:
        self.inner = FixtureTransport()

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/forecast"):
            return httpx.Response(500, json={"title": "Unexpected Problem"})
        return await self.inner.handle_async_request(request)


def run(
    world: dict[str, Any], when: datetime, transport: httpx.AsyncBaseTransport | None = None
) -> CollectSummary:
    settings = world["settings"]

    async def go() -> CollectSummary:
        store = ObservationStore.from_url(settings.database_url, clock=lambda: when)
        try:
            return await collect(
                settings,
                store=store,
                archive=archive_from_url(settings.archive_url),
                transport=transport,
                clock=lambda: when,
                read_models=world["sink"],
            )
        finally:
            await store.dispose()

    return asyncio.run(go())


@given("the recorded 12-hour forecast with 14 periods", target_fixture="world")
def world(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return new_world(database_url, tmp_path)


@when("a collector run writes rows")
def collected(world: dict[str, Any]) -> None:
    summary = run(world, RUN_AT)
    [nws] = [s for s in summary.outcomes if s.source == NWS_FORECAST]
    assert nws.status == "ok"


@when("a later run cannot fetch the 12-hour forecast")
def later(world: dict[str, Any]) -> None:
    run_at = RUN_AT + timedelta(hours=7)
    world["later"] = run(world, run_at, transport=NoForecast())


def check_outlook(daily: dict[str, Any]) -> None:
    assert len(daily["periods"]) == 14
    assert [p["number"] for p in daily["periods"]] == list(range(1, 15))
    by_day = {d["day"]: d for d in daily["days"]}
    christmas = by_day["2026-12-25"]
    assert christmas["day_period"]["name"] == "Christmas Day"
    assert christmas["night_period"]["name"] == "Friday Night"
    assert christmas["day_period"]["short"] == "Chance Light Rain then Partly Sunny"
    assert christmas["night_period"]["pop"] == 91
    assert "detailed" in christmas["day_period"] and christmas["day_period"]["detailed"]
    for d in daily["days"]:
        for kind in ("day_period", "night_period"):
            if d[kind] is not None:
                assert d[kind]["icon"] in ICONS
    assert by_day["2026-12-26"]["day_period"]["icon"] == "rain"


@then("daily.json pairs each day with its day and night narrative and an icon")
def paired(world: dict[str, Any]) -> None:
    check_outlook(document(world, "daily.json"))


@then("that run is partial and daily.json still has the narrative")
def kept(world: dict[str, Any]) -> None:
    [nws] = [s for s in world["later"].outcomes if s.source == NWS_FORECAST]
    assert nws.status == "partial" and nws.error and "forecast periods" in nws.error
    check_outlook(document(world, "daily.json"))
