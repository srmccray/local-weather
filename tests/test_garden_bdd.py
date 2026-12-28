"""US-0082 scenarios: degree days and chill hours in garden.json (TASK-0082)."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from pytest_bdd import given, scenarios, then, when

from almanac.history import MODELLED, DailyNormal, DailyRecord
from almanac.history_store import HistoryStore
from almanac.hourly_store import HourlyStore
from ingestion.archive import archive_from_url
from ingestion.backfill import backfill
from ingestion.collector import STATIONS, collect
from ingestion.publish import publish_read_models, sink_from_url
from ingestion.scheduler_policy import SOURCES
from observations.aggregate import ObservationKey, ObservationRecord, ObservationValues
from observations.store import ObservationStore
from tests.test_history_rollups_bdd import RUN_AT, settings_for, with_store

scenarios("garden.feature")

ZONE = ZoneInfo("America/Los_Angeles")
TODAY = RUN_AT.astimezone(ZONE).date()  # 2026-12-24
NOV1 = datetime(2026, 11, 1, 7, tzinfo=UTC)  # local midnight


def by_hand(tmax_c: float, tmin_c: float) -> float:
    """The modified method, written out: °F, cap 86, floor 50, mean minus 50."""
    hi = max(50.0, min(86.0, tmax_c * 1.8 + 32))
    lo = max(50.0, min(86.0, tmin_c * 1.8 + 32))
    return (hi + lo) / 2 - 50


def summer(day: date) -> tuple[float, float]:
    """A seasonal cycle: cool winters, a 31 °C peak in late July."""
    k = (day - date(2026, 1, 1)).days
    return 12 + 19 * max(0.0, 1 - abs(k - 205) / 120), 2 + 12 * max(0.0, 1 - abs(k - 205) / 140)


@given("a recorded year of daily history and the 1991-2020 normals", target_fixture="world")
def year(database_url: str, tmp_path: Path) -> dict[str, Any]:
    settings = settings_for(database_url, tmp_path)
    days = [TODAY - timedelta(days=n) for n in range(365, -1, -1)]
    era5 = [DailyRecord("era5", "era5:48.25,-122.50", d, MODELLED, *summer(d), 1.0) for d in days]
    normals = [
        DailyNormal("USC00451783", d.month, d.day, summer(d)[0] - 1, summer(d)[1] - 1, 2.0)
        for d in days
        if d.year == 2026
    ]

    async def work(store: ObservationStore) -> None:
        history = HistoryStore(store.engine)
        await history.record("era5", era5, TODAY)
        await history.record_normals(normals)

    with_store(settings, work)
    jan1 = [d for d in days if d >= date(2026, 1, 1)]
    return {
        "settings": settings,
        "site": tmp_path / "site",
        "expected": sum(by_hand(*summer(d)) for d in jan1),
        "expected_normal": sum(by_hand(summer(d)[0] - 1, summer(d)[1] - 1) for d in jan1),
        "days": len(jan1),
    }


@given("ERA5 hourly temperatures since November 1 and newer C1035 readings", target_fixture="world")
def hours(database_url: str, tmp_path: Path) -> dict[str, Any]:
    settings = settings_for(database_url, tmp_path)
    # ERA5 through Dec 19: every 4th hour is warm (10 °C), the rest cold (5 °C).
    era5_end = datetime(2026, 12, 20, tzinfo=UTC)
    modelled = []
    t = NOV1 - timedelta(hours=5)  # a few hours before the season, which must not count
    while t < era5_end:
        modelled.append((t, 10.0 if t.hour % 4 == 0 else 5.0))
        t += timedelta(hours=1)
    in_season = [(t, v) for t, v in modelled if t >= NOV1]
    # C1035 every 6 minutes from Dec 19 18:00 (overlapping ERA5) to RUN_AT: 3 °C.
    readings = []
    t = datetime(2026, 12, 19, 18, tzinfo=UTC)
    while t <= RUN_AT:
        readings.append(
            ObservationRecord(
                ObservationKey("nws:C1035", "C1035", t), ObservationValues(temperature_c=3.0), t
            )
        )
        t += timedelta(minutes=6)

    async def work(store: ObservationStore) -> None:
        await HourlyStore(store.engine).record("era5", modelled)
        await store.record_observations("nws-observations", readings)

    with_store(settings, work)
    last_era5 = in_season[-1][0]
    station_hours = int((RUN_AT - last_era5).total_seconds() // 3600)
    return {
        "settings": settings,
        "site": tmp_path / "site",
        "era5_cold": sum(1 for _, v in in_season if v <= 7.22),
        "station_hours": station_hours,
    }


@given("no hourly history yet", target_fixture="world")
def empty(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return {"settings": settings_for(database_url, tmp_path)}


@when("garden.json is published")
def published(world: dict[str, Any]) -> None:
    async def work(store: ObservationStore) -> Any:
        sink = sink_from_url(f"file://{world['site']}")
        assert sink is not None
        return await publish_read_models(store, sink, STATIONS, RUN_AT, ZONE)

    with_store(world["settings"], work)
    world["doc"] = json.loads((world["site"] / "garden.json").read_text())


@when("the daily backfill runs for chill hours")
def fill(world: dict[str, Any]) -> None:
    settings = world["settings"]
    raw = archive_from_url(settings.archive_url)

    async def work(store: ObservationStore) -> Any:
        history = HistoryStore(store.engine)
        first = await backfill(settings, history, raw, TODAY, only="era5-hourly")
        second = await backfill(settings, history, raw, TODAY, only="era5-hourly")
        rows = await HourlyStore(store.engine).since("era5", datetime(2026, 1, 1, tzinfo=UTC))
        return first, second, rows

    world["first"], world["second"], world["rows"] = with_store(settings, work)


@then("growing degree days to date match a hand calculation within 1 degree day")
def gdd(world: dict[str, Any]) -> None:
    g = world["doc"]["gdd"]
    assert abs(g["total_f"] - world["expected"]) <= 1
    assert (g["since"], g["days"], g["missing"], g["base_f"], g["cap_f"]) == (
        "2026-01-01", world["days"], 0, 50.0, 86.0,
    )  # fmt: skip
    assert g["total_f"] > 1000  # a real summer, not a degenerate zero


@then("the normal to date uses the same modified base-50°F method")
def normal(world: dict[str, Any]) -> None:
    g = world["doc"]["gdd"]
    assert abs(g["normal_f"] - world["expected_normal"]) <= 1
    assert g["normal_f"] < g["total_f"]  # the normals are 1 °C cooler


@then("chill hours count every hour at or below 45°F once, and the station hours as estimated")
def chill(world: dict[str, Any]) -> None:
    c = world["doc"]["chill"]
    assert (c["since"], c["threshold_f"]) == ("2026-11-01", 45.0)
    assert c["estimated"] == world["station_hours"]
    assert c["hours"] == world["era5_cold"] + world["station_hours"]
    assert datetime.fromisoformat(c["through"]) == RUN_AT.replace(minute=0)


@then("every hour since November 1 is stored, and a second run adds none")
def stored(world: dict[str, Any]) -> None:
    [first] = [s for s in world["first"].sources if s.source == "era5-hourly"]
    [second] = [s for s in world["second"].sources if s.source == "era5-hourly"]
    expected = ((TODAY - date(2026, 11, 1)).days + 1) * 24
    assert (first.status, first.rows) == ("ok", expected)
    assert (second.status, second.rows) == ("ok", 0)
    assert len(world["rows"]) == expected
    assert world["rows"][0][0] == datetime(2026, 11, 1, tzinfo=UTC)
    assert first.completed_through == TODAY


FIXTURE = Path(__file__).parents[1] / "src/providers/fixtures/open_meteo/forecast.json"


@given("the recorded Open-Meteo forecast with 6 cm soil temperature", target_fixture="world")
def soil_fixture(database_url: str, tmp_path: Path) -> dict[str, Any]:
    hourly = json.loads(FIXTURE.read_text())["hourly"]
    soil = dict(zip(hourly["time"], hourly["soil_temperature_6cm_best_match"], strict=True))
    return {
        "settings": settings_for(database_url, tmp_path),
        "site": tmp_path / "site",
        "soil": soil,
    }


@when("the Open-Meteo collector runs and publishes")
def collect_open_meteo(world: dict[str, Any]) -> None:
    settings = world["settings"]

    async def work(store: ObservationStore) -> Any:
        return await collect(
            settings,
            store=store,
            archive=archive_from_url(settings.archive_url),
            clock=lambda: RUN_AT,
            sources=tuple(s for s in SOURCES if s.name == "open-meteo"),
            read_models=sink_from_url(f"file://{world['site']}"),
        )

    world["summary"] = with_store(settings, work)
    world["doc"] = json.loads((world["site"] / "garden.json").read_text())


@then("garden.json gives the current soil temperature and a mean for each full local day")
def soil_doc_check(world: dict[str, Any]) -> None:
    soil, values = world["doc"]["soil"], world["soil"]
    assert soil["depth_cm"] == 6
    assert soil["now_c"] == values[RUN_AT.strftime("%Y-%m-%dT%H:%M")]
    assert [d["date"] for d in soil["days"]] == [str(TODAY + timedelta(days=k)) for k in range(7)]
    # Dec 24 local has only 8 forecast hours (from 16:00), too few for a mean.
    assert soil["days"][0]["mean_c"] is None
    dec25 = [v for t, v in values.items() if "2026-12-25T08:00" <= t <= "2026-12-26T07:00"]
    assert soil["days"][1]["mean_c"] == round(sum(dec25) / len(dec25), 1)
    assert all(d["mean_c"] is not None for d in soil["days"][1:])
