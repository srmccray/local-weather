"""US-0087 scenarios: the 2-hour nowcast through the Open-Meteo port and the domain (TASK-0087)."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime, timedelta
from importlib.resources import files
from typing import Any

from pytest_bdd import given, scenarios, then, when

from core.location import TOWN_LAT, TOWN_LON
from core.settings import Settings
from forecasts.nowcast import nowcast, nowcast_doc, slots
from providers.open_meteo import FixtureTransport, build_open_meteo_adapter

scenarios("nowcast.feature")

NOW = datetime(2026, 12, 28, 15, 0, tzinfo=UTC)
RECORDED = json.loads((files("providers") / "fixtures" / "open_meteo" / "nowcast.json").read_text())
MODELS = ("ncep_rrfs_conus", "gfs_hrrr")


def shaped(rain: dict[str, list[float]]) -> dict[str, Any]:
    """The recorded response's shape, relabelled from 15:15, with each model's amounts."""
    body = json.loads(json.dumps(RECORDED))
    labels = [(NOW + timedelta(minutes=15 * (k + 1))).strftime("%Y-%m-%dT%H:%M") for k in range(8)]
    block = {"time": labels}
    for model in MODELS:
        block[f"precipitation_{model}"] = rain.get(model, [0.0] * 8)
        block[f"snowfall_{model}"] = [0.0] * 8
    body["minutely_15"] = block
    return body


def run(world: dict[str, Any], body: dict[str, Any]) -> dict[str, Any]:
    transport = FixtureTransport()
    transport.nowcast_body = json.dumps(body).encode()
    settings = Settings(_env_file=None, environment="test", provider_mode="fixtures")

    async def fetch() -> dict[str, Any]:
        async with build_open_meteo_adapter(settings, transport) as adapter:
            return await adapter.nowcast()

    payload = asyncio.run(fetch())
    world["requests"] = transport.requests
    cast = nowcast(slots(payload, NOW), world.get("alerts", ()))
    assert cast is not None
    return nowcast_doc(cast)


@given(
    "a recorded-shape 15-minute forecast where rain reaches the town point at 15:15",
    target_fixture="world",
)
def arriving() -> dict[str, Any]:
    wet = [0.0, 0.3, 0.4, 0.5, 0.3, 0.0, 0.0, 0.0]
    return {"body": shaped({m: wet for m in MODELS})}


@given("the recorded dry 15-minute forecast", target_fixture="world")
def recorded_dry() -> dict[str, Any]:
    return {"body": shaped({})}


@when("the nowcast is computed at 15:00")
def compute(world: dict[str, Any]) -> None:
    world["doc"] = run(world, world["body"])


@when("the nowcast is computed with a Flood Watch active for Island County")
def compute_with_alert(world: dict[str, Any]) -> None:
    world["alerts"] = [("Small Craft Advisory", ["PZZ134"]), ("Flood Watch", ["WAZ333"])]
    world["doc"] = run(world, world["body"])


@then("it says light rain starts at 15:15, within 10 minutes")
def starts(world: dict[str, Any]) -> None:
    doc = world["doc"]
    assert doc["kind"] == "rain" and doc["intensity"] == "light" and doc["precip"] == "rain"
    start = datetime.fromisoformat(doc["start"])
    assert abs(start - (NOW + timedelta(minutes=15))) <= timedelta(minutes=10)
    assert doc["end"] == (NOW + timedelta(minutes=75)).isoformat()
    assert doc["confidence"] == "high" and doc["models"] == list(MODELS)


@then("on a dry forecast it says there is no rain in the next 2 hours")
def dry(world: dict[str, Any]) -> None:
    doc = run(world, shaped({}))
    assert doc["kind"] == "dry" and doc["start"] is None and doc["alert"] is None
    assert doc["horizon"] == (NOW + timedelta(hours=2)).isoformat()
    assert [s["rate_mmh"] for s in doc["slots"]] == [0.0] * 8


@then("with scattered cells it says showers are possible without a start time")
def scattered(world: dict[str, Any]) -> None:
    cells = [0.0, 0.2, 0.0, 0.0, 0.3, 0.0, 0.2, 0.0]
    doc = run(world, shaped({m: cells for m in MODELS}))
    assert doc["kind"] == "showers" and doc["start"] is None and doc["intensity"] is None


@then("it is dry and names the Flood Watch instead of promising no rain")
def defers(world: dict[str, Any]) -> None:
    assert world["doc"]["kind"] == "dry" and world["doc"]["alert"] == "Flood Watch"


@then("the only request asked both 15-minute models for 9 slots at the town point")
def town_request(world: dict[str, Any]) -> None:
    (request,) = world["requests"]
    params = request.url.params
    assert params["models"] == ",".join(MODELS)
    assert params["minutely_15"] == "precipitation,snowfall"
    # 9 labels: the first covers the quarter-hour already past, leaving 8 ahead.
    assert params["forecast_minutely_15"] == "9"
    assert (float(params["latitude"]), float(params["longitude"])) == (TOWN_LAT, TOWN_LON)
