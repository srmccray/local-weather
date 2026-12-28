"""US-0025 scenarios: local-day rollups, history.json and GET /api/v1/history/days."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, date, datetime, timedelta
from importlib.resources import files
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from pytest_bdd import given, scenarios, then, when

from almanac.history import MODELLED, OBSERVED, DailyRecord, parse_normals
from almanac.history_store import HistoryStore
from almanac.rollups import Sample, day_bounds, local_days, roll_up
from core.settings import Settings
from ingestion.archive import archive_from_url
from ingestion.backfill import COUPEVILLE_SID
from ingestion.collector import collect
from ingestion.publish import sink_from_url
from ingestion.scheduler_policy import SOURCES
from observations.store import ObservationStore
from tests.identity_sandbox import signed_in_client

scenarios("history_rollups.feature")

ZONE = ZoneInfo("America/Los_Angeles")
NWS = files("providers") / "fixtures" / "nws"
#: 21:00 PST on Dec 24: every recorded report falls on that local day.
RUN_AT = datetime(2026, 12, 25, 5, 0, tzinfo=UTC)
OBSERVATIONS_ONLY = tuple(s for s in SOURCES if s.name == "nws-observations")


def settings_for(database_url: str, tmp_path: Path) -> Settings:
    return Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=database_url,
        archive_url=f"file://{tmp_path / 'archive'}",
    )


def with_store(settings: Settings, work: Any) -> Any:
    async def go() -> Any:
        store = ObservationStore.from_url(settings.database_url, clock=lambda: RUN_AT)
        try:
            return await work(store)
        finally:
            await store.dispose()

    return asyncio.run(go())


def seed_normals(settings: Settings) -> None:
    payload = json.loads(
        (files("providers") / "fixtures" / "acis" / "coupeville_normals.json").read_text()
    )

    async def work(store: ObservationStore) -> None:
        await HistoryStore(store.engine).record_normals(parse_normals(payload, COUPEVILLE_SID))

    with_store(settings, work)


def every_quarter_hour(day: date) -> list[Sample]:
    start, end = day_bounds(day, ZONE)
    out, t = [], start.astimezone(UTC)
    while t < end:
        out.append(Sample(t, temperature_c=5.0 + t.hour / 10, gust_ms=8.0, precip_mm=0.2))
        t += timedelta(minutes=15)
    return out


@given("hourly observations across the March DST change", target_fixture="world")
def spring(tmp_path: Path) -> dict[str, Any]:
    day = date(2027, 3, 14)
    return {
        "day": day,
        "samples": every_quarter_hour(day - timedelta(days=1))
        + every_quarter_hour(day)
        + every_quarter_hour(day + timedelta(days=1)),
    }


@given("hourly observations across the November DST change", target_fixture="world")
def autumn(tmp_path: Path) -> dict[str, Any]:
    day = date(2027, 11, 7)
    return {
        "day": day,
        "samples": every_quarter_hour(day - timedelta(days=1))
        + every_quarter_hour(day)
        + every_quarter_hour(day + timedelta(days=1)),
    }


@when("the rollup runs")
def rollup(world: dict[str, Any]) -> None:
    days = local_days(world["samples"], ZONE)
    world["rollups"] = {d: roll_up(d, s) for d, s in days.items()}


@then("that local day aggregates 23 hourly samples")
def check_23(world: dict[str, Any]) -> None:
    r = world["rollups"]
    day = world["day"]
    assert r[day].hours == 23
    assert r[day - timedelta(days=1)].hours == r[day + timedelta(days=1)].hours == 24
    assert r[day].precip_mm == round(23 * 0.2, 2)


@then("that local day aggregates 25 hourly samples")
def check_25(world: dict[str, Any]) -> None:
    r = world["rollups"]
    assert r[world["day"]].hours == 25
    assert r[world["day"]].precip_mm == round(25 * 0.2, 2)


@given("a day of recorded airport observations", target_fixture="world")
def recorded_world(database_url: str, tmp_path: Path) -> dict[str, Any]:
    settings = settings_for(database_url, tmp_path)
    seed_normals(settings)
    return {"settings": settings, "site": tmp_path / "site" / "data"}


@when("a collector run writes them")
def run_collector(world: dict[str, Any]) -> None:
    settings: Settings = world["settings"]

    async def work(store: ObservationStore) -> Any:
        return await collect(
            settings,
            store=store,
            archive=archive_from_url(settings.archive_url),
            clock=lambda: RUN_AT,
            sources=OBSERVATIONS_ONLY,
            read_models=sink_from_url(f"file://{world['site']}"),
        )

    world["summary"] = with_store(settings, work)


def recorded(station: str) -> list[dict[str, Any]]:
    payload = json.loads((NWS / f"observations_{station}.json").read_text())
    return [f["properties"] for f in payload["features"]]


@then(
    "`history.json` has that local day from `nws-observed` with its high, low, mean, rain "
    "and gust, and the Coupeville normal"
)
def check_history_json(world: dict[str, Any]) -> None:
    doc = json.loads((world["site"] / "history.json").read_text())
    days = doc["days"]
    assert len(days) == 366 and days[-1]["date"] == "2026-12-24"
    assert days[0]["date"] == "2025-12-24"
    today = days[-1]
    # No station reaches 18 hours, so the fullest wins: KNUW reports in five clock
    # hours (23Z to 03Z), K0S9 in four (none at 03Z). With nothing else for the day,
    # the partial rollup is shown as a last resort (TASK-0050).
    assert today["sources"]["temperature"] == {
        "source": "nws-observed",
        "station": "KNUW",
        "kind": "partial",
        "hours": 5,
    }
    reports = recorded("KNUW")
    temps = [p["temperature"]["value"] for p in reports if p["temperature"]["value"] is not None]

    def kmh(name: str) -> list[float]:
        return [p[name]["value"] / 3.6 for p in reports if p[name]["value"] is not None]

    # KNUW reported no gusts in this window, so the highest wind stands in.
    gusts = kmh("windGust") or kmh("windSpeed")
    assert not kmh("windGust")
    assert today["tmax_c"] == max(temps) and today["tmin_c"] == min(temps)
    assert today["tmin_c"] <= today["tmean_c"] <= today["tmax_c"]
    assert abs(today["gust_ms"] - max(gusts)) < 0.01
    assert today["normal_tmax_c"] is not None and today["normal_tmin_c"] is not None
    assert today["anomaly_c"] == round(
        (today["tmax_c"] + today["tmin_c"]) / 2
        - (today["normal_tmax_c"] + today["normal_tmin_c"]) / 2,
        2,
    )
    assert days[0]["tmax_c"] is None and days[0]["sources"]["temperature"] is None

    async def work(store: ObservationStore) -> list[DailyRecord]:
        return await HistoryStore(store.engine).day(date(2026, 12, 24))

    [row] = with_store(world["settings"], work)
    assert (row.source, row.station, row.kind, row.hours) == ("nws-observed", "KNUW", OBSERVED, 5)


@given("ERA5 and CoCoRaHS days and no observations for them", target_fixture="world")
def backfilled(database_url: str, tmp_path: Path) -> dict[str, Any]:
    settings = settings_for(database_url, tmp_path)
    seed_normals(settings)
    day = date(2026, 12, 10)
    era5 = [
        DailyRecord(
            "era5",
            "era5:48.25,-122.50",
            day + timedelta(days=i),
            MODELLED,
            8.0 + i,
            2.0,
            4.0,
            None,
            12.0,
        )
        for i in range(3)
    ]
    rain = [
        DailyRecord(
            "cocorahs-greenbank", "US1WAIS0022", day + timedelta(days=1), OBSERVED, precip_mm=7.6
        )
    ]

    async def work(store: ObservationStore) -> None:
        history = HistoryStore(store.engine)
        await history.record("era5", era5, day + timedelta(days=2))
        await history.record("cocorahs-greenbank", rain, day + timedelta(days=1))

    with_store(settings, work)
    return {"settings": settings, "day": day}


@when("the owner calls `GET /api/v1/history/days`")
def call_days(world: dict[str, Any]) -> None:
    start = world["day"]
    with signed_in_client(world["settings"], clock=lambda: RUN_AT) as client:
        world["response"] = client.get(
            f"/api/v1/history/days?start={start}&end={start + timedelta(days=3)}"
        )
        world["too_long"] = client.get("/api/v1/history/days?start=2025-01-01&end=2026-12-01")


@then("temperatures come from ERA5 labelled modelled and rain from CoCoRaHS")
def check_days(world: dict[str, Any]) -> None:
    assert world["response"].status_code == 200, world["response"].text
    days = world["response"].json()
    assert [d["date"] for d in days] == ["2026-12-10", "2026-12-11", "2026-12-12", "2026-12-13"]
    era5 = {"source": "era5", "station": "era5:48.25,-122.50", "kind": "modelled", "hours": None}
    assert [d["sources"]["temperature"] for d in days] == [era5, era5, era5, None]
    assert [d["tmax_c"] for d in days] == [8.0, 9.0, 10.0, None]
    assert [d["precip_mm"] for d in days] == [4.0, 7.6, 4.0, None]
    assert days[1]["sources"]["precip"] == {
        "source": "cocorahs-greenbank",
        "station": "US1WAIS0022",
        "kind": "observed",
        "hours": None,
    }
    assert days[0]["gust_ms"] == 12.0
    # 8 °C/2 °C is a 41 °F mean: 24 heating degree days.
    assert days[0]["hdd"] == 24.0 and days[0]["cdd"] == 0.0
    assert world["too_long"].status_code == 422


def rollup_against_era5(database_url: str, tmp_path: Path, day: date, hours: int) -> dict:
    settings = settings_for(database_url, tmp_path)
    era5 = DailyRecord("era5", "era5:48.25,-122.50", day, MODELLED, 9.0, 3.0, 1.0, None, 10.0)
    rollup = DailyRecord(
        "nws-observed", "KPAE", day, OBSERVED, 5.0, 4.0, 0.5, None, 6.0, tmean_c=4.5, hours=hours
    )

    async def work(store: ObservationStore) -> None:
        history = HistoryStore(store.engine)
        await history.record("era5", [era5], day)
        await history.record("nws-observed", [rollup], day)

    with_store(settings, work)
    return {"settings": settings, "day": day}


@given(
    "an ERA5 day and an nws-observed rollup of 8 hours for the same local day",
    target_fixture="world",
)
def partial_day(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return rollup_against_era5(database_url, tmp_path, date(2026, 12, 10), 8)


@given(
    "an ERA5 day and an nws-observed rollup of 23 hours for the spring DST day",
    target_fixture="world",
)
def dst_day(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return rollup_against_era5(database_url, tmp_path, date(2026, 3, 8), 23)


@then("the day's temperature comes from ERA5 labelled modelled")
def check_era5_wins(world: dict[str, Any]) -> None:
    day = world["response"].json()[0]
    assert day["sources"]["temperature"]["source"] == "era5"
    assert day["sources"]["temperature"]["kind"] == "modelled"
    assert (day["tmax_c"], day["gust_ms"]) == (9.0, 10.0)
    # Rain follows the same rule: the partial rollup's 0.5 mm yields to ERA5's 1.0.
    assert day["precip_mm"] == 1.0 and day["sources"]["precip"]["source"] == "era5"


@then("the day's temperature comes from nws-observed")
def check_rollup_wins(world: dict[str, Any]) -> None:
    day = world["response"].json()[0]
    assert day["sources"]["temperature"] == {
        "source": "nws-observed",
        "station": "KPAE",
        "kind": "observed",
        "hours": None,
    }
    assert (day["tmax_c"], day["tmin_c"]) == (5.0, 4.0)
