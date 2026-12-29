"""US-0058 scenarios: rain Brier scores in verification.json and GET /api/v1/verification."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, scenarios, then, when

from ingestion.observation_mapping import to_record
from observations.store import ObservationStore
from providers.nws_normalize import parse_observation
from tests.test_verification_bdd import NOW, job_world, run_db, run_verify_job, seed, vintage

scenarios("rain_verification.feature")


def wet(hour: datetime) -> float:
    """A measurable 1 mm every fourth hour; a trace (0.2 mm, under 0.25) every other hour."""
    return 1.0 if hour.hour % 4 == 0 else 0.2 if hour.hour % 2 else 0.0


#: NWS knows when it rains; best_match always says 50 %. gfs_hrrr has no PoP at all.
POPS = {
    ("nws", "gridpoint"): lambda hour: 80.0 if wet(hour) >= 0.25 else 10.0,
    ("open-meteo", "best_match"): lambda hour: 50.0,
}


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch, database_url: str, tmp_path: Path) -> dict[str, Any]:
    return job_world(monkeypatch, database_url, tmp_path)


@given("recorded PoP vintages and the hourly precipitation they verify against")
def pop_vintages(world: dict[str, Any]) -> None:
    issues = [NOW - timedelta(days=7) + timedelta(hours=h) for h in range(72)]
    world["issues"] = issues
    vintages = [vintage(s, m, t, (24, 48, 72), pop) for (s, m), pop in POPS.items() for t in issues]
    vintages += [vintage("open-meteo", "gfs_hrrr", t, (24, 48, 72)) for t in issues]
    seed(world["db"], 10, vintages, wet)


@given("40 matched hours with no rain")
def dry(world: dict[str, Any]) -> None:
    issues = [NOW - timedelta(days=6) + timedelta(hours=h) for h in range(40)]
    seed(
        world["db"],
        8,
        [vintage("nws", "gridpoint", t, (24,), lambda hour: 20.0) for t in issues],
        lambda hour: 0.0,
    )


#: The hours the METAR scenarios report and forecast: 30 whole hours from 3 days ago.
HOURS = [NOW - timedelta(days=3) + timedelta(hours=h) for h in range(30)]


def metar(
    station: str, at: datetime, raw: str | None, precip_mm: float | None = None
) -> dict[str, Any]:
    """An NWS ``/observations`` feature as the API sends it."""
    return {
        "properties": {
            "timestamp": at.isoformat(),
            "rawMessage": raw or "",
            "temperature": {"unitCode": "wmoUnit:degC", "value": 6.0, "qualityControl": "V"},
            "precipitationLastHour": {
                "unitCode": "wmoUnit:mm",
                "value": precip_mm,
                "qualityControl": "V" if precip_mm is not None else "Z",
            },
        }
    }


def record(world: dict[str, Any], station: str, payloads: list[dict[str, Any]]) -> None:
    records = [to_record(parse_observation(p, station), NOW) for p in payloads]

    async def work(store: ObservationStore) -> None:
        await store.record_observations("nws", records)

    run_db(world["db"], work)


def stamp(at: datetime) -> str:
    return at.strftime("%d%H%MZ")


@given(
    "30 hours of routine KPAE METARs with no precipitation group, each followed by a "
    "five-minute report"
)
def routine_dry_hours(world: dict[str, Any]) -> None:
    payloads = []
    for hour in HOURS:
        at = hour + timedelta(minutes=53)
        raw = f"KPAE {stamp(at)} 16011KT 10SM OVC020 06/04 A2979 RMK AO2 SLP090 T00610044"
        payloads += [metar("KPAE", at, raw), metar("KPAE", hour + timedelta(minutes=55), None)]
    record(world, "KPAE", payloads)


@given(
    "30 hours where a SPECI reports 0.5 mm, the routine METAR 1.3 mm and a five-minute report none"
)
def wet_hours(world: dict[str, Any]) -> None:
    payloads = []
    for hour in HOURS:
        speci, routine = hour + timedelta(minutes=20), hour + timedelta(minutes=53)
        payloads += [
            metar("KPAE", speci, f"KPAE {stamp(speci)} 5SM -RA RMK AO2 P0002", 0.5),
            metar("KPAE", routine, f"KPAE {stamp(routine)} 5SM -RA RMK AO2 SLP090 P0005", 1.3),
            metar("KPAE", hour + timedelta(minutes=55), None),
        ]
    record(world, "KPAE", payloads)


@given("30 hours of K0S9 reports with no precipitation value")
def gaugeless(world: dict[str, Any]) -> None:
    record(world, "K0S9", [metar("K0S9", h + timedelta(minutes=35), None) for h in HOURS])


@given("NWS forecasts of 30 % for those hours, issued 24 h before")
def thirty_percent(world: dict[str, Any]) -> None:
    issues = [h - timedelta(hours=24) for h in HOURS]
    seed(world["db"], 0, [vintage("nws", "gridpoint", t, (24,), lambda hour: 30.0) for t in issues])


@when("the verify job runs")
def verify(world: dict[str, Any]) -> None:
    run_verify_job(world)


def rain_cells(world: dict[str, Any]) -> dict[tuple[str, str, int], dict[str, Any]]:
    return {(c["source"], c["model"], c["lead_h"]): c for c in world["doc"]["rain"]}


@then(
    "verification.json has Brier score and skill at 24, 48 and 72 h, matching hand-computed values"
)
def check_brier(world: dict[str, Any]) -> None:
    got = rain_cells(world)
    assert set(got) == {(s, m, lead) for (s, m) in POPS for lead in (24, 48, 72)}
    for (s, m), pop in POPS.items():
        for lead in (24, 48, 72):
            valid = [t + timedelta(hours=lead) for t in world["issues"]]
            outcomes = [1 if wet(v) >= 0.25 else 0 for v in valid]
            score = sum((pop(v) / 100 - o) ** 2 for v, o in zip(valid, outcomes, strict=True))
            score /= len(valid)
            base = sum(outcomes) / len(outcomes)
            cell = got[(s, m, lead)]
            assert (cell["n"], cell["wet"], cell["pending"]) == (72, 18, False)
            assert cell["brier"] == round(score, 4)
            assert cell["skill"] == round(1 - score / (base * (1 - base)), 3)
    # NWS (0.0325) beats the 50 % guess (0.25), which is worse than the base rate (skill < 0).
    for lead in (24, 48, 72):
        assert got[("nws", "gridpoint", lead)]["rank"] == 1
        assert got[("open-meteo", "best_match", lead)]["rank"] == 2
        assert (
            got[("open-meteo", "best_match", lead)]["skill"]
            < 0
            < got[("nws", "gridpoint", lead)]["skill"]
        )
    assert world["doc"]["rain_not_scored"] == [{"source": "open-meteo", "model": "gfs_hrrr"}]
    assert world["doc"]["rain_skipped_hours"] == 0
    api = world["api"].json()
    assert api["rain"] == world["doc"]["rain"]
    assert api["rain_not_scored"] == world["doc"]["rain_not_scored"]


@then("the rain cells are pending because fewer than 3 hours were wet")
def check_dry(world: dict[str, Any]) -> None:
    [cell] = world["doc"]["rain"]
    assert (cell["n"], cell["wet"], cell["pending"], cell["rank"]) == (40, 0, True, None)
    # Forecasting 20 % for 40 dry hours is not "perfect": its Brier is 0.04 and skill is
    # undefined, because there was no rain to beat.
    assert cell["brier"] == 0.04 and cell["skill"] is None


def nws_24(world: dict[str, Any]) -> dict[str, Any]:
    return rain_cells(world)[("nws", "gridpoint", 24)]


@then("every hour is scored as dry and none is skipped")
def all_dry(world: dict[str, Any]) -> None:
    cell = nws_24(world)
    assert (cell["n"], cell["wet"]) == (30, 0)
    assert world["doc"]["rain_skipped_hours"] == 0


@then("every hour is scored as wet")
def all_wet(world: dict[str, Any]) -> None:
    cell = nws_24(world)
    assert (cell["n"], cell["wet"]) == (30, 30)
    assert world["doc"]["rain_skipped_hours"] == 0


@then("no hour is scored and every hour is counted as skipped")
def all_skipped(world: dict[str, Any]) -> None:
    assert world["doc"]["rain"] == []
    assert world["doc"]["rain_skipped_hours"] == 30
