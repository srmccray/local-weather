"""US-0014 scenarios: CO-OPS sources through collect(), GET /api/v1/tides and tides.json."""

from __future__ import annotations

import asyncio
import json
import math
from datetime import UTC, datetime, timedelta
from importlib.resources import files
from pathlib import Path
from typing import Any

import httpx
from pytest_bdd import given, parsers, scenarios, then, when

from core.settings import Settings
from ingestion.archive import archive_from_url
from ingestion.collector import CollectSummary, collect
from ingestion.publish import sink_from_url
from ingestion.scheduler_policy import SOURCES
from observations.store import ObservationStore
from providers.coops import FixtureTransport
from tests.identity_sandbox import signed_in_client

scenarios("tides.feature")

COOPS = files("providers") / "fixtures" / "coops"
#: Just after the recorded water levels end (2026-12-25 19:36Z), on the first recorded tide day.
RUN_AT = datetime(2026, 12, 25, 19, 40, tzinfo=UTC)
TIDES_ONLY = tuple(s for s in SOURCES if s.name.startswith("coops-"))


def recorded(name: str) -> dict[str, Any]:
    return dict(json.loads((COOPS / name).read_text()))


class SurgeTransport(FixtureTransport):
    """The recorded CO-OPS fake with the newest observation raised by ``raise_m``."""

    def __init__(self, raise_m: float) -> None:
        super().__init__()
        self.raise_m = raise_m

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if request.url.params.get("product") != "water_level":
            return await super().handle_async_request(request)
        payload = recorded("water_level_9444900.json")
        predicted = {
            row["t"]: float(row["v"]) for row in recorded("predictions_9444900.json")["predictions"]
        }
        newest = payload["data"][-1]
        newest["v"] = f"{predicted[newest['t']] + self.raise_m:.3f}"
        return httpx.Response(200, json=payload, request=request)


def new_world(database_url: str, tmp_path: Path) -> dict[str, Any]:
    settings = Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=database_url,
        archive_url=f"file://{tmp_path / 'archive'}",
    )
    return {"settings": settings, "site": tmp_path / "site" / "data", "transport": None}


def run(world: dict[str, Any], when: datetime) -> CollectSummary:
    settings: Settings = world["settings"]
    transport = world["transport"]

    async def go() -> CollectSummary:
        store = ObservationStore.from_url(settings.database_url, clock=lambda: when)
        try:
            return await collect(
                settings,
                store=store,
                archive=archive_from_url(settings.archive_url),
                clock=lambda: when,
                sources=TIDES_ONLY,
                read_models=sink_from_url(f"file://{world['site']}"),
                transports={"coops": transport} if transport else None,
            )
        finally:
            await store.dispose()

    return asyncio.run(go())


def tides(world: dict[str, Any], days: int, at: datetime = RUN_AT) -> dict[str, Any]:
    with signed_in_client(world["settings"], clock=lambda: at) as client:
        response = client.get(f"/api/v1/tides?days={days}")
    assert response.status_code == 200, response.text
    return dict(response.json())


@given("the recorded `9447883` prediction fixture", target_fixture="world")
@given("the recorded CO-OPS fixtures", target_fixture="world")
@given("the tide predictions were collected", target_fixture="world")
@given("the recorded year of Greenbank high/low predictions", target_fixture="world")
def recorded_world(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return new_world(database_url, tmp_path)


@given(
    parsers.parse("an observed water level {metres:f} m above prediction at Port Townsend"),
    target_fixture="world",
)
def surge_world(database_url: str, tmp_path: Path, metres: float) -> dict[str, Any]:
    world = new_world(database_url, tmp_path)
    world["transport"] = SurgeTransport(metres)
    return world


@when("the tide sources are collected and the owner calls `GET /api/v1/tides?days=1`")
def collect_and_call(world: dict[str, Any]) -> None:
    run(world, RUN_AT)
    world["response"] = tides(world, 1)


@when("the tides endpoint is called")
def call_after_collect(world: dict[str, Any]) -> None:
    run(world, RUN_AT)
    world["response"] = tides(world, 2)


@when("the same predictions are collected again the next day")
def collect_twice(world: dict[str, Any]) -> None:
    run(world, RUN_AT)
    world["first"] = tides(world, 7)
    world["summary"] = run(world, RUN_AT + timedelta(days=1))
    world["second"] = tides(world, 7)


@when("a collector run writes rows")
def collect_once(world: dict[str, Any]) -> None:
    world["summary"] = run(world, RUN_AT)


@then("the response lists alternating high and low events with heights in metres relative to MLLW")
def check_extremes(world: dict[str, Any]) -> None:
    body = world["response"]
    events = body["extremes"]
    assert body["station"] == "9447883" and len(events) >= 1
    kinds = [e["kind"] for e in events]
    assert all(a != b for a, b in zip(kinds, kinds[1:], strict=False))
    assert all(-3.0 < e["height_m"] < 5.0 for e in events)
    end = RUN_AT + timedelta(days=1)
    assert all(RUN_AT <= datetime.fromisoformat(e["time"]) < end for e in events)


@then(parsers.parse("`surge_m` is {metres:f} for that time"))
def check_surge(world: dict[str, Any], metres: float) -> None:
    latest = world["response"]["water_level"]["latest"]
    assert world["response"]["water_level"]["station"] == "9444900"
    assert latest["time"].startswith("2026-12-25T19:36")
    assert abs(latest["surge_m"] - metres) < 1e-6


@then("no extreme is duplicated and the run reports 0 inserted")
def check_idempotent(world: dict[str, Any]) -> None:
    outcome = next(o for o in world["summary"].outcomes if o.source == "coops-tides")
    assert outcome.status == "ok" and outcome.inserted == 0
    times = [e["time"] for e in world["second"]["extremes"]]
    assert len(times) == len(set(times))
    assert set(times) <= {e["time"] for e in world["first"]["extremes"]} | set(times)


@then("tides.json carries the next 7 days of extremes and the latest surge")
def check_read_model(world: dict[str, Any]) -> None:
    assert "tides.json" in world["summary"].published
    doc = json.loads((world["site"] / "tides.json").read_text())
    assert doc["location"]["label"] == "Greenbank, WA"
    end = RUN_AT + timedelta(days=7)
    times = [datetime.fromisoformat(e["time"]) for e in doc["extremes"]]
    assert times and all(RUN_AT <= t < end for t in times)
    assert max(times) > RUN_AT + timedelta(days=6)
    assert doc["water_level"]["latest"]["surge_m"] is not None


@then("tides.json has the 98th-percentile king threshold and marks the highs at or above it")
def check_king(world: dict[str, Any]) -> None:
    doc = json.loads((world["site"] / "tides.json").read_text())
    year = [
        float(p["v"])
        for p in recorded("hilo_9447883.json")["predictions"]
        if p["type"] == "H"
        and RUN_AT
        <= datetime.fromisoformat(p["t"]).replace(tzinfo=UTC)
        < RUN_AT + timedelta(days=365)
    ]
    assert len(year) > 700  # the fetch reaches a year ahead
    ranked = sorted(year)
    assert doc["king_threshold_m"] == ranked[math.ceil(0.98 * len(ranked)) - 1] == 3.964
    kings = [e["time"] for e in doc["extremes"] if e["king"]]
    # The late-December king tides at Greenbank.
    assert kings == [
        "2026-12-26T15:25:00+00:00",
        "2026-12-27T16:06:00+00:00",
        "2026-12-28T16:46:00+00:00",
    ]
    assert all(e["kind"] == "high" for e in doc["extremes"] if e["king"])
    api = tides(world, 7)
    assert api["king_threshold_m"] == 3.964
    # The API serialises UTC as `Z`.
    assert [e["time"] for e in api["extremes"] if e["king"]] == [
        k.replace("+00:00", "Z") for k in kings
    ]
