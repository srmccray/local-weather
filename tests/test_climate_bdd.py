"""US-0026 scenarios: GET /api/v1/climate/today and climate.json."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from pytest_bdd import given, parsers, scenarios, then, when

from almanac.history import OBSERVED, DailyNormal, DailyRecord, f_to_c
from almanac.history_store import HistoryStore
from core.settings import Settings
from ingestion.archive import archive_from_url
from ingestion.collector import collect
from ingestion.publish import sink_from_url
from ingestion.scheduler_policy import SOURCES
from observations.store import ObservationStore
from tests.identity_sandbox import signed_in_client

scenarios("climate.feature")

#: 21:00 PST on 2026-12-24.
RUN_AT = datetime(2026, 12, 25, 5, 0, tzinfo=UTC)
SID = "USC00451783"


def coupeville(year: int, tmax_f: float, tmin_f: float) -> DailyRecord:
    return DailyRecord(
        "acis-coupeville", SID, date(year, 12, 24), OBSERVED, f_to_c(tmax_f), f_to_c(tmin_f), 2.0
    )


#: 1931 to 1970: highs 40 + (year % 13) °F, lows 20 + (year % 11) °F.
FORTY = [coupeville(y, 40 + y % 13, 20 + y % 11) for y in range(1931, 1971)]


def world_for(
    database_url: str,
    tmp_path: Path,
    rows: list[DailyRecord],
    normal: DailyNormal | None,
    observed: DailyRecord | None = None,
) -> dict[str, Any]:
    settings = Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=database_url,
        archive_url=f"file://{tmp_path / 'archive'}",
    )

    async def go() -> None:
        store = ObservationStore.from_url(database_url)
        try:
            history = HistoryStore(store.engine)
            await history.record("acis-coupeville", rows, date(2020, 8, 31))
            if normal:
                await history.record_normals([normal])
            if observed:
                await history.record("nws-observed", [observed], observed.day)
        finally:
            await store.dispose()

    asyncio.run(go())
    return {"settings": settings, "site": tmp_path / "site" / "data"}


@given("forty years of Coupeville days for December 24", target_fixture="world")
def forty_years(database_url: str, tmp_path: Path) -> dict[str, Any]:
    normal = DailyNormal(SID, 12, 24, f_to_c(46), f_to_c(36), 5.0)
    return world_for(database_url, tmp_path, FORTY, normal)


@given(
    parsers.parse(
        "a normal high of {normal:d} degF, a record high of {record:d} degF in {year:d} "
        "and an observed high of {observed:d}"
    ),
    target_fixture="world",
)
def broken(
    database_url: str, tmp_path: Path, normal: int, record: int, year: int, observed: int
) -> dict[str, Any]:
    rows = [r for r in FORTY if r.day.year != year] + [coupeville(year, record, 30)]
    today = DailyRecord(
        "nws-observed", "KNUW", date(2026, 12, 24), OBSERVED, f_to_c(observed), f_to_c(40), None
    )
    return world_for(
        database_url,
        tmp_path,
        rows,
        DailyNormal(SID, 12, 24, f_to_c(normal), f_to_c(36), 5.0),
        today,
    )


@when("the owner calls `GET /api/v1/climate/today` for 2026-12-24")
def call(world: dict[str, Any]) -> None:
    with signed_in_client(world["settings"], clock=lambda: RUN_AT) as client:
        response = client.get("/api/v1/climate/today?date=2026-12-24")
        default = client.get("/api/v1/climate/today")
    assert response.status_code == 200, response.text
    world["body"] = response.json()
    # Without a date it is local today, which is still Dec 24 at 21:00 PST.
    assert default.json()["date"] == "2026-12-24"


@then(
    "the record high and low and their years match those days, labelled with the station "
    "and period of record"
)
def check_records(world: dict[str, Any]) -> None:
    body = world["body"]
    highs = {y: 40 + y % 13 for y in range(1931, 1971)}
    lows = {y: 20 + y % 11 for y in range(1931, 1971)}
    top, bottom = max(highs.values()), min(lows.values())
    high, low = body["records"]["high"], body["records"]["low"]
    assert round(high["value_c"] * 9 / 5 + 32) == top
    assert high["year"] == max(y for y, v in highs.items() if v == top) and high["tied"]
    assert round(low["value_c"] * 9 / 5 + 32) == bottom
    assert low["year"] == max(y for y, v in lows.items() if v == bottom) and low["tied"]
    assert body["records"]["years"] == 40
    assert body["station"] == {"id": SID, "name": "Coupeville", "period": "1931–1970"}
    assert round(body["normal"]["tmax_c"] * 9 / 5 + 32) == 46
    assert body["observed"] == {
        "tmax_c": None,
        "tmin_c": None,
        "station": None,
        "hours": None,
    }
    assert body["departure_high_c"] is None and body["new_record"] is None


@then("the high departs by the 11 degF difference and the record is reported broken")
def check_broken(world: dict[str, Any]) -> None:
    body = world["body"]
    assert round(body["departure_high_c"] * 9 / 5) == 11
    assert body["records"]["high"] == {"value_c": f_to_c(55), "year": 1934, "tied": False}
    assert body["new_record"] == "high"
    assert body["observed"]["station"] == "KNUW"


@when("a collector run publishes the read models")
def publish(world: dict[str, Any]) -> None:
    settings: Settings = world["settings"]

    async def go() -> None:
        store = ObservationStore.from_url(settings.database_url, clock=lambda: RUN_AT)
        try:
            await collect(
                settings,
                store=store,
                archive=archive_from_url(settings.archive_url),
                clock=lambda: RUN_AT,
                sources=tuple(s for s in SOURCES if s.name == "nws-observations"),
                read_models=sink_from_url(f"file://{world['site']}"),
            )
        finally:
            await store.dispose()

    asyncio.run(go())


@then("`climate.json` has today's normal and records and every day of this month so far")
def check_climate_json(world: dict[str, Any]) -> None:
    doc = json.loads((world["site"] / "climate.json").read_text())
    assert doc["date"] == "2026-12-24"
    assert doc["records"]["years"] == 40 and doc["station"]["period"] == "1931–1970"
    assert [d["date"] for d in doc["month"]] == [f"2026-12-{d:02d}" for d in range(1, 25)]
    # The run rolled up today's recorded reports, so today has an observed high.
    assert doc["observed"]["station"] == "KNUW" and doc["observed"]["tmax_c"] is not None
    assert doc["departure_high_c"] == round(doc["observed"]["tmax_c"] - doc["normal"]["tmax_c"], 2)
    assert doc["month"][-1]["sources"]["temperature"]["source"] == "nws-observed"


@then("`climate.json` observed carries today's 5-hour rollup and the departures come from it")
def check_so_far(world: dict[str, Any]) -> None:
    doc = json.loads((world["site"] / "climate.json").read_text())
    # Today is always partial until evening; climate.json still compares it (TASK-0050).
    assert doc["observed"]["hours"] == 5 and doc["observed"]["station"] == "KNUW"
    assert doc["departure_low_c"] == round(doc["observed"]["tmin_c"] - doc["normal"]["tmin_c"], 2)
