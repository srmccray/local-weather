"""US-0119 scenarios: the collector publishes the blended forecast (TASK-0119)."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any

from pytest_bdd import given, scenarios, then, when

from forecasts.selection import Pick
from forecasts.selection_store import SelectionStore
from forecasts.store import ForecastStore
from forecasts.vintages import Vintage
from observations.store import ObservationStore
from tests.test_read_models_bdd import RUN_AT, document, new_world, run

scenarios("blended_forecast.feature")

ECMWF = ("open-meteo", "ecmwf_ifs025")
HRRR = ("open-meteo", "gfs_hrrr")


def picked(database_url: str, picks: list[Pick]) -> None:
    async def go() -> None:
        store = ObservationStore.from_url(database_url, clock=lambda: RUN_AT)
        try:
            await SelectionStore(store.engine).replace(picks, RUN_AT)
        finally:
            await store.dispose()

    asyncio.run(go())


def stored(world: dict[str, Any], source: str, model: str) -> Vintage:
    async def go() -> Vintage | None:
        store = ObservationStore.from_url(world["settings"].database_url)
        try:
            return await ForecastStore(store.engine).latest(source, model)
        finally:
            await store.dispose()

    vintage = asyncio.run(go())
    assert vintage is not None
    return vintage


@given(
    "ECMWF is picked for temperature with a bias of +0.5 °C and HRRR for rain chance",
    target_fixture="world",
)
def ecmwf_and_hrrr(database_url: str, tmp_path: Path) -> dict[str, Any]:
    picked(
        database_url,
        [
            Pick("temperature", *ECMWF, 0.5, "best over the last 90 days", False),
            Pick("rain_chance", *HRRR, 0.0, "best over the last 90 days", False),
        ],
    )
    return new_world(database_url, tmp_path)


@given("nothing has been picked yet", target_fixture="world")
def nothing(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return new_world(database_url, tmp_path)


@when("the collector publishes the read models")
def publish(world: dict[str, Any]) -> None:
    run(world, RUN_AT)
    world["hourly"] = document(world, "hourly.json")
    world["daily"] = document(world, "daily.json")
    world["nws"] = {h.valid_at: h for h in stored(world, "nws", "gridpoint").hours}


def by_hour(vintage: Vintage, field: str) -> dict[datetime, float | None]:
    return {h.valid_at: getattr(h, field) for h in vintage.hours}


def hours(world: dict[str, Any]) -> list[dict[str, Any]]:
    got = world["hourly"]["hours"]
    assert len(got) == 48
    return [{**h, "valid_at": datetime.fromisoformat(h["valid_at"])} for h in got]


@then("each hour of the 48 hours is ECMWF minus 0.5 °C, or NWS where ECMWF has no value")
def temperatures(world: dict[str, Any]) -> None:
    ecmwf = by_hour(stored(world, *ECMWF), "temperature_c")
    world["filled"] = {"temperature": 0, "rain_chance": 0}
    changed = 0
    for h in hours(world):
        theirs = ecmwf.get(h["valid_at"])
        nws = world["nws"][h["valid_at"]].temperature_c
        if theirs is None:
            assert h["temperature_c"] == nws
            world["filled"]["temperature"] += 1
        else:
            assert h["temperature_c"] == round(theirs - 0.5, 2)
            changed += h["temperature_c"] != nws
    assert changed > 0, "the fixtures must give ECMWF hours that differ from NWS"


@then("each hour's rain chance is HRRR's, or NWS where HRRR has no value")
def rain_chance(world: dict[str, Any]) -> None:
    hrrr = by_hour(stored(world, *HRRR), "precip_probability_pct")
    for h in hours(world):
        theirs = hrrr.get(h["valid_at"])
        if theirs is None:
            assert h["precip_probability_pct"] == world["nws"][h["valid_at"]].precip_probability_pct
            world["filled"]["rain_chance"] += 1
        else:
            assert h["precip_probability_pct"] == theirs


@then("NWS values are kept beside them, in the hours and the days")
def kept(world: dict[str, Any]) -> None:
    for h in hours(world):
        nws = world["nws"][h["valid_at"]]
        assert h["temperature_nws_c"] == nws.temperature_c
        assert h["precip_probability_nws_pct"] == nws.precip_probability_pct
    days = world["daily"]["days"]
    assert days and all("temperature_max_nws_c" in d for d in days)
    # The blend moves the days too: some high or low differs from NWS's own.
    assert any(
        (d["temperature_max_c"], d["temperature_min_c"])
        != (d["temperature_max_nws_c"], d["temperature_min_nws_c"])
        for d in days
    )


@then("selection says what was picked and how many hours kept NWS")
def says(world: dict[str, Any]) -> None:
    got = {s["variable"]: s for s in world["hourly"]["selection"]}
    assert world["daily"]["selection"] == world["hourly"]["selection"]
    assert (got["temperature"]["model"], got["temperature"]["bias_c"]) == ("ecmwf_ifs025", 0.5)
    assert got["rain_chance"]["model"] == "gfs_hrrr"
    assert not got["temperature"]["stale"] and not got["rain_chance"]["stale"]
    # filled_hours counts every hour ahead; the 48 shown are a part of them.
    for variable in ("temperature", "rain_chance"):
        assert got[variable]["filled_hours"] >= world["filled"][variable]


@then("every hour and day equals its NWS value")
def plain(world: dict[str, Any]) -> None:
    for h in hours(world):
        assert h["temperature_c"] == h["temperature_nws_c"]
        assert h["precip_probability_pct"] == h["precip_probability_nws_pct"]
    for d in world["daily"]["days"]:
        assert d["temperature_max_c"] == d["temperature_max_nws_c"]
        assert d["temperature_min_c"] == d["temperature_min_nws_c"]
        assert d["precip_probability_max_pct"] == d["precip_probability_max_nws_pct"]


@then("selection says NWS is used for both variables because nothing was chosen yet")
def unpicked(world: dict[str, Any]) -> None:
    got = world["hourly"]["selection"]
    assert [(s["variable"], s["source"], s["fallback"], s["reason"]) for s in got] == [
        ("temperature", "nws", True, "not chosen yet"),
        ("rain_chance", "nws", True, "not chosen yet"),
    ]
