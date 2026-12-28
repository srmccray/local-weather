"""US-0075 scenarios: the Data Explorer's series, coverage and stations API (TASK-0075)."""

from __future__ import annotations

import asyncio
import math
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pytest_bdd import given, scenarios, then, when

from almanac.history import DailyRecord
from almanac.history_store import HistoryStore
from composition.app import create_app
from observations.aggregate import ObservationKey, ObservationRecord, ObservationValues
from observations.store import ObservationStore
from tests.identity_sandbox import signed_in_client
from tests.test_history_rollups_bdd import settings_for

scenarios("explorer_api.feature")

NOW = datetime(2026, 12, 20, tzinfo=UTC)
DAY = NOW - timedelta(days=1)


def temperature(t: datetime) -> float:
    """A diurnal wave with a little deterministic wiggle, so extremes fall inside buckets."""
    hours = (t - NOW).total_seconds() / 3600
    return round(5 + 4 * math.sin(hours * math.pi / 12) + 0.3 * math.sin(hours * 7.1), 3)


def run(database_url: str, work: Any, clock: datetime = NOW) -> Any:
    async def go() -> Any:
        store = ObservationStore.from_url(database_url, clock=lambda: clock)
        try:
            return await work(store)
        finally:
            await store.dispose()

    return asyncio.run(go())


def observe(database_url: str, station: str, times: list[datetime]) -> list[tuple[datetime, float]]:
    rows = [(t, temperature(t)) for t in times]
    records = [
        ObservationRecord(
            ObservationKey(f"nws:{station}", station, t),
            ObservationValues(temperature_c=v, wind_gust_ms=None),
            NOW,
        )
        for t, v in rows
    ]

    async def work(store: ObservationStore) -> None:
        await store.record_observations("nws-observations", records)

    run(database_url, work)
    return rows


@pytest.fixture
def world(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return {"db": database_url, "settings": settings_for(database_url, tmp_path)}


def owner_get(world: dict[str, Any], path: str, params: Any) -> Any:
    with signed_in_client(world["settings"]) as client:
        return client.get(path, params=params)


@given("30 days of 6-minute C1035 observations in the store")
def six_minute(world: dict[str, Any]) -> None:
    world["start"], world["end"] = NOW - timedelta(days=30), NOW
    times = [world["start"] + timedelta(minutes=6 * k) for k in range(30 * 240)]
    world["rows"] = observe(world["db"], "C1035", times)


@given("40 hourly KPAE observations")
def hourly(world: dict[str, Any]) -> None:
    times = [NOW - timedelta(hours=40) + timedelta(hours=h, minutes=53) for h in range(40)]
    world["rows"] = observe(world["db"], "KPAE", times)


@when("the owner requests temperature for C1035 over those days in 300 buckets")
def request_buckets(world: dict[str, Any]) -> None:
    params = {
        "variable": "temperature_c",
        "station": "C1035",
        "from": world["start"].isoformat(),
        "to": world["end"].isoformat(),
        "buckets": 300,
    }
    world["response"] = owner_get(world, "/api/v1/series", params)


@then("the response has 300 buckets, each with min, max, mean, first, last and n")
def check_buckets(world: dict[str, Any]) -> None:
    response = world["response"]
    assert response.status_code == 200
    assert response.headers["cache-control"] == "private, max-age=60"
    body = response.json()
    assert (body["variable"], body["unit"], body["kind"]) == ("temperature_c", "°C", "observations")
    [s] = body["series"]
    assert (s["station"], s["n"], s["points"]) == ("C1035", 30 * 240, None)
    assert len(s["buckets"]) == 300
    assert all(set(b) == {"t", "min", "max", "mean", "first", "last", "n"} for b in s["buckets"])
    assert sum(b["n"] for b in s["buckets"]) == 30 * 240


@then("the bucket minimum and maximum equal the true extremes of the rows they cover")
def check_extremes(world: dict[str, Any]) -> None:
    [s] = world["response"].json()["series"]
    width = (world["end"] - world["start"]) / 300
    for i, b in enumerate(s["buckets"]):
        lo = world["start"] + width * i
        covered = [v for t, v in world["rows"] if lo <= t < lo + width]
        assert datetime.fromisoformat(b["t"]) == lo
        assert (b["min"], b["max"], b["n"]) == (min(covered), max(covered), len(covered))
        assert (b["first"], b["last"]) == (covered[0], covered[-1])
        assert b["mean"] == round(sum(covered) / len(covered), 4)


@when("the owner requests them in 300 buckets")
def request_points(world: dict[str, Any]) -> None:
    params = {
        "variable": "temperature_c",
        "station": ["KPAE", "KNUW"],
        "from": (NOW - timedelta(days=2)).isoformat(),
        "to": NOW.isoformat(),
    }
    world["response"] = owner_get(world, "/api/v1/series", params)


@then("the response holds the 40 points themselves")
def check_points(world: dict[str, Any]) -> None:
    kpae, knuw = world["response"].json()["series"]
    assert (kpae["station"], kpae["n"], kpae["buckets"]) == ("KPAE", 40, None)
    assert [(datetime.fromisoformat(p["t"]), p["v"]) for p in kpae["points"]] == world["rows"]
    assert (knuw["station"], knuw["n"], knuw["points"]) == ("KNUW", 0, [])


@given("a fixture ledger where nws-observations failed for 3 runs and open-meteo skipped one slot")
def ledger(world: dict[str, Any]) -> None:
    hourly = [DAY - timedelta(hours=1) + timedelta(hours=h, minutes=2) for h in range(25)]
    three_hourly = [DAY - timedelta(hours=1) + timedelta(hours=3 * k, minutes=5) for k in range(9)]
    skipped = DAY + timedelta(hours=8, minutes=5)
    failed = {DAY + timedelta(hours=h, minutes=2) for h in (5, 6, 7)}

    async def succeed(store: ObservationStore) -> None:
        for t in hourly:
            if t not in failed:
                await store.record_succeeded_run("nws-observations", t, 1)
        for t in three_hourly:
            if t != skipped:
                await store.record_succeeded_run("open-meteo", t, 1)

    async def fail(store: ObservationStore) -> None:
        await store.record_failed_run("nws-observations", "ConnectError: timed out")

    run(world["db"], succeed)
    for t in sorted(failed):
        run(world["db"], fail, clock=t)
    world["failed"] = sorted(failed)


@when("the owner requests coverage for that day")
def request_coverage(world: dict[str, Any]) -> None:
    params = {"from": DAY.isoformat(), "to": NOW.isoformat()}
    world["response"] = owner_get(world, "/api/v1/coverage", params)


@then("nws-observations has 3 hours with failed counts and open-meteo has 1 missed hour")
def check_coverage(world: dict[str, Any]) -> None:
    response = world["response"]
    assert response.status_code == 200
    providers = {p["provider"]: p for p in response.json()["providers"]}
    nws = providers["nws-observations"]
    assert nws["cadence_h"] == 1
    failed = [c for c in nws["hours"] if c["counts"].get("failed")]
    assert [datetime.fromisoformat(c["t"]) for c in failed] == [
        t.replace(minute=0) for t in world["failed"]
    ]
    assert all(c["counts"] == {"failed": 1} and not c["missed"] for c in failed)
    assert len(nws["hours"]) == 24 and not any(c["missed"] or c["late"] for c in nws["hours"])
    om = providers["open-meteo"]
    assert om["cadence_h"] == 3
    missed = [datetime.fromisoformat(c["t"]) for c in om["hours"] if c["missed"]]
    assert missed == [DAY + timedelta(hours=8)]
    late = [datetime.fromisoformat(c["t"]) for c in om["hours"] if c["late"]]
    assert late == [DAY + timedelta(hours=11)]
    # Scheduled providers that never ran are listed, with nothing to mark.
    assert providers["coops-tides"]["hours"] == []


@given("ERA5 daily history for 1950 and 40 hourly KPAE observations")
def daily(world: dict[str, Any]) -> None:
    hourly(world)
    days = [date(1950, 1, 1) + timedelta(days=d) for d in range(365)]
    records = [DailyRecord("era5", "cell", d, "modelled", tmax_c=d.month + 0.5) for d in days]

    async def work(store: ObservationStore) -> None:
        await HistoryStore(store.engine).record("era5", records, days[-1])

    run(world["db"], work)


@when("the owner lists the stations and requests daily highs for 1950")
def request_daily(world: dict[str, Any]) -> None:
    with signed_in_client(world["settings"]) as client:
        world["stations"] = client.get("/api/v1/stations").json()
        world["response"] = client.get(
            "/api/v1/series",
            params={
                "variable": "daily.tmax_c",
                "station": "era5",
                "from": "1950-01-01T00:00:00Z",
                "to": "1950-12-31T23:59:59Z",
                "buckets": 400,
            },
        )


@then("the stations include KPAE with temperature and era5 with daily highs")
def check_stations(world: dict[str, Any]) -> None:
    by = {s["station"]: s for s in world["stations"]}
    assert by["KPAE"]["kind"] == "observations" and by["KPAE"]["n"] == 40
    assert by["KPAE"]["variables"] == ["temperature_c"]
    assert by["era5"]["kind"] == "daily" and by["era5"]["n"] == 365
    assert by["era5"]["variables"] == ["daily.tmax_c"]
    assert by["era5"]["first"].startswith("1950-01-01")


@then("the 1950 series holds 365 points")
def check_daily(world: dict[str, Any]) -> None:
    body = world["response"].json()
    assert (body["kind"], body["unit"]) == ("daily", "°C")
    [s] = body["series"]
    assert s["n"] == 365 and len(s["points"]) == 365
    assert s["points"][0]["v"] == 1.5 and s["points"][-1]["v"] == 12.5


@when("requests exceed the limits or carry no session")
def refused(world: dict[str, Any]) -> None:
    base = {"variable": "temperature_c", "station": "KPAE", "from": "2026-01-01T00:00:00Z"}
    cases = {
        "range": {**base, "to": "2027-02-06T00:00:00Z"},
        "buckets": {**base, "to": "2026-01-02T00:00:00Z", "buckets": 1001},
        "variable": {**base, "variable": "home_lat", "to": "2026-01-02T00:00:00Z"},
        "stations": {**base, "station": ["A", "B", "C", "D", "E"], "to": "2026-01-02T00:00:00Z"},
    }
    with signed_in_client(world["settings"]) as client:
        world["refused"] = {k: client.get("/api/v1/series", params=v) for k, v in cases.items()}
        world["coverage"] = client.get(
            "/api/v1/coverage",
            params={"from": "2026-01-01T00:00:00Z", "to": "2026-02-02T00:00:00Z"},
        )
    anonymous = TestClient(create_app(world["settings"]))
    world["anonymous"] = [
        anonymous.get(p, params=cases["buckets"] if p.endswith("series") else {}).status_code
        for p in ("/api/v1/series", "/api/v1/coverage", "/api/v1/stations")
    ]


@then("over-limit requests answer 422 with the limit and unsigned ones answer 401")
def check_refused(world: dict[str, Any]) -> None:
    got = world["refused"]
    assert {k: r.status_code for k, r in got.items()} == dict.fromkeys(got, 422)
    assert got["range"].json()["detail"] == "observation ranges are at most 400 days"
    assert got["buckets"].json()["detail"] == "buckets must be 1 to 1000"
    assert got["variable"].json()["detail"] == "unknown variable 'home_lat'"
    assert world["coverage"].status_code == 422
    assert world["coverage"].json()["detail"] == "coverage ranges are at most 31 days"
    assert world["anonymous"] == [401, 401, 401]


@given("observations with 10 calm hours and 30 hours from the south-southwest")
def winds(world: dict[str, Any]) -> None:
    start = NOW - timedelta(hours=40)
    records = []
    for h in range(40):
        calm = h < 10
        # Three 6-minute reports per hour, so hours (not reports) must be what is counted.
        for m in (0, 6, 12):
            records.append(
                ObservationRecord(
                    ObservationKey("nws:C1035", "C1035", start + timedelta(hours=h, minutes=m)),
                    ObservationValues(
                        wind_speed_ms=0.0 if calm else 6.0 + m / 6,
                        wind_dir_deg=None if calm else 200.0 + m / 3,
                    ),
                    NOW,
                )
            )

    async def work(store: ObservationStore) -> None:
        await store.record_observations("nws-observations", records)

    run(world["db"], work)
    world["start"] = start


@when("the owner requests the wind rose for that range")
def request_rose(world: dict[str, Any]) -> None:
    params = {"station": "C1035", "from": world["start"].isoformat(), "to": NOW.isoformat()}
    world["response"] = owner_get(world, "/api/v1/wind-rose", params)


@then("the SSW sector holds 30 hours and the rose reports 10 calm hours separately")
def check_rose(world: dict[str, Any]) -> None:
    response = world["response"]
    assert response.status_code == 200
    body = response.json()
    assert (body["hours"], body["calm"], body["variable"]) == (40, 10, 0)
    assert body["bins_ms"] == [0.5, 4.0, 8.0, 13.0]
    sectors = {s["sector"]: s for s in body["sectors"]}
    assert len(sectors) == 16 and sectors["N"]["deg"] == 0 and sectors["SSW"]["deg"] == 202.5
    assert sectors["SSW"]["hours"] == [0, 30, 0, 0]
    assert sum(sum(s["hours"]) for s in body["sectors"]) == 30
