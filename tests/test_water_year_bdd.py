"""US-0027 scenarios: GET /api/v1/climate/water-year and climate.json."""

from __future__ import annotations

import asyncio
import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from pytest_bdd import given, scenarios, then, when

from almanac.history import OBSERVED, DailyNormal, DailyRecord
from almanac.history_store import HistoryStore
from core.settings import Settings
from observations.store import ObservationStore
from tests.identity_sandbox import signed_in_client
from tests.test_climate_bdd import RUN_AT
from tests.test_climate_bdd import publish as run_collector

scenarios("water_year.feature")

SID = "USC00451783"
START = date(2026, 10, 1)
TODAY = date(2026, 12, 24)


def days(first: date, last: date) -> list[date]:
    return [first + timedelta(days=i) for i in range((last - first).days + 1)]


def seed(database_url: str, **rows: list[DailyRecord]) -> None:
    async def go() -> None:
        store = ObservationStore.from_url(database_url)
        try:
            history = HistoryStore(store.engine)
            for source, records in rows.items():
                await history.record(source.replace("_", "-"), records, records[-1].day)
        finally:
            await store.dispose()

    asyncio.run(go())


@given(
    "CoCoRaHS rain of 2 mm a day since 2026-10-01 and a normal of 1 mm a day",
    target_fixture="world",
)
def rain(database_url: str, tmp_path: Path) -> dict[str, Any]:
    gauge = [
        DailyRecord("cocorahs-greenbank", "US1WAIS0022", d, OBSERVED, None, None, 2.0)
        for d in days(START, TODAY)
    ]
    seed(database_url, cocorahs_greenbank=gauge)

    async def normals() -> None:
        store = ObservationStore.from_url(database_url)
        try:
            leap = days(date(2024, 1, 1), date(2024, 12, 31))
            await HistoryStore(store.engine).record_normals(
                [DailyNormal(SID, d.month, d.day, 10.0, 5.0, 1.0) for d in leap]
            )
        finally:
            await store.dispose()

    asyncio.run(normals())
    settings = Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=database_url,
        archive_url=f"file://{tmp_path / 'archive'}",
    )
    return {"settings": settings, "site": tmp_path / "site" / "data", "url": database_url}


@given("Coupeville water years 1950 to 1960 with one incomplete year")
def coupeville(world: dict[str, Any]) -> None:
    rows = []
    for wy in range(1950, 1961):
        for d in days(date(wy - 1, 10, 1), date(wy, 9, 30)):
            if wy == 1955 and d.day > 10:
                continue  # 1955 is mostly missing, so it is never the driest
            rows.append(
                DailyRecord("acis-coupeville", SID, d, OBSERVED, None, None, float(wy - 1945) / 10)
            )
    seed(world["url"], acis_coupeville=rows)


@when("the owner calls `GET /api/v1/climate/water-year` for 2026-12-24")
def call(world: dict[str, Any]) -> None:
    with signed_in_client(world["settings"], clock=lambda: RUN_AT) as client:
        response = client.get("/api/v1/climate/water-year?date=2026-12-24")
    assert response.status_code == 200, response.text
    world["body"] = response.json()


@then("the total is the sum since October 1 at 200% of normal, with every day from CoCoRaHS")
def check_total(world: dict[str, Any]) -> None:
    body = world["body"]
    n = len(days(START, TODAY))
    assert (body["water_year"], body["start"], body["through"]) == (
        2027,
        "2026-10-01",
        "2026-12-24",
    )
    assert body["total_mm"] == 2.0 * n and body["normal_to_date_mm"] == 1.0 * n
    assert body["percent_of_normal"] == 200 and body["missing_days"] == 0
    assert body["sources"] == {"cocorahs-greenbank": n}
    assert len(body["series"]) == n and body["series"][-1]["cumulative_mm"] == 2.0 * n
    assert body["context"] is None


@then("the wettest and driest are complete years and this year ranks among them")
def check_context(world: dict[str, Any]) -> None:
    ctx = world["body"]["context"]
    assert ctx["wettest"]["water_year"] == 1960
    assert ctx["driest"]["water_year"] == 1950  # 1955 is incomplete, so it is skipped
    assert (ctx["first_year"], ctx["last_year"]) == (1950, 1960)
    # Oct 1 to Dec 24 of each year is 85 days of (wy-1945)/10 mm, all below 2 mm a day.
    assert ctx["rank"] == 1 and ctx["of"] == 11


@when("a collector run publishes the read models")
def publish(world: dict[str, Any]) -> None:
    run_collector(world)


@then("`climate.json` has the water year through today")
def check_json(world: dict[str, Any]) -> None:
    wy = json.loads((world["site"] / "climate.json").read_text())["water_year"]
    assert (wy["water_year"], wy["start"], wy["through"]) == (2027, "2026-10-01", "2026-12-24")
    assert wy["percent_of_normal"] == 200
    assert wy["sources"]["cocorahs-greenbank"] == len(days(START, TODAY))
