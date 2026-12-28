"""US-0057 scenarios: the verify job, verification.json and GET /api/v1/verification."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, scenarios, then, when

from forecasts.store import ForecastStore
from forecasts.vintages import ForecastHour, Vintage
from observations.aggregate import ObservationKey, ObservationRecord, ObservationValues
from observations.store import ObservationStore
from tests.identity_sandbox import signed_in_client
from tests.test_history_rollups_bdd import settings_for
from tests.test_lambda_entrypoint_bdd import load_handler

scenarios("verification.feature")

NOW = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
#: Each model's error against the observation, by valid hour (forecast - observed, °C).
ERRORS = {
    ("nws", "gridpoint"): lambda hour: 1.0,
    ("open-meteo", "best_match"): lambda hour: 2.0 if hour.hour % 2 == 0 else -2.0,
    ("open-meteo", "gfs_hrrr"): lambda hour: -0.5,
}


def observed_c(hour: datetime) -> float:
    return 5.0 + hour.hour % 5


def run_db(database_url: str, work: Any) -> Any:
    async def go() -> Any:
        store = ObservationStore.from_url(database_url, clock=lambda: NOW)
        try:
            return await work(store)
        finally:
            await store.dispose()

    return asyncio.run(go())


def seed(
    database_url: str,
    days_back: int,
    vintages: list[Vintage],
    rain: Callable[[datetime], float | None] = lambda hour: None,
) -> None:
    """KPAE reports at :53 for ``days_back`` days (with ``rain`` mm), and ``vintages``."""
    start = NOW - timedelta(days=days_back)
    reports = [
        ObservationRecord(
            ObservationKey("nws:KPAE", "KPAE", start + timedelta(hours=h, minutes=53)),
            ObservationValues(
                temperature_c=observed_c(start + timedelta(hours=h)),
                precip_last_hour_mm=rain(start + timedelta(hours=h)),
            ),
            NOW,
        )
        for h in range(days_back * 24)
    ]

    async def work(store: ObservationStore) -> None:
        await store.record_observations("nws", reports)
        forecasts = ForecastStore(store.engine)
        for v in vintages:
            await forecasts.append(v)

    run_db(database_url, work)


def vintage(
    source: str,
    model: str,
    issued: datetime,
    leads: range | tuple[int, ...],
    pop: Callable[[datetime], float | None] = lambda hour: None,
) -> Vintage:
    error = ERRORS.get((source, model), lambda hour: 0.0)
    hours = tuple(
        ForecastHour(
            issued + timedelta(hours=lead),
            temperature_c=observed_c(issued + timedelta(hours=lead))
            + error(issued + timedelta(hours=lead)),
            precip_probability_pct=pop(issued + timedelta(hours=lead)),
        )
        for lead in leads
    )
    return Vintage(source, model, issued, issued, hours)


def job_world(monkeypatch: pytest.MonkeyPatch, database_url: str, tmp_path: Path) -> dict[str, Any]:
    """The Lambda handler, publishing to a file sink under ``tmp_path``."""
    site = tmp_path / "site"
    monkeypatch.setenv("READ_MODEL_URL", f"file://{site}")
    module = load_handler(monkeypatch, database_url)
    return {"module": module, "site": site, "db": database_url, "tmp": tmp_path}


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch, database_url: str, tmp_path: Path) -> dict[str, Any]:
    return job_world(monkeypatch, database_url, tmp_path)


@given(
    "recorded vintages from NWS and two Open-Meteo models and the hourly observations they "
    "verify against"
)
def three_sources(world: dict[str, Any]) -> None:
    # Hourly issues from 7 to 4 days ago, each with hours at leads 6, 24, 48, 72 and 96.
    issues = [NOW - timedelta(days=7) + timedelta(hours=h) for h in range(72)]
    world["issues"] = issues
    seed(
        world["db"],
        10,
        [vintage(s, m, t, (6, 24, 48, 72, 96)) for (s, m) in ERRORS for t in issues],
    )


@given("a model with 10 matched hours at 72 h")
def thin(world: dict[str, Any]) -> None:
    issues = [NOW - timedelta(days=6) + timedelta(hours=h) for h in range(10)]
    seed(world["db"], 8, [vintage("open-meteo", "gem_hrdps_continental", t, (72,)) for t in issues])


@given("vintages older than 30 days pruned to verification leads")
def pruned(world: dict[str, Any]) -> None:
    issues = [NOW - timedelta(days=45) + timedelta(hours=h) for h in range(30)]
    seed(world["db"], 50, [vintage("nws", "gridpoint", t, range(1, 100)) for t in issues])

    async def prune(store: ObservationStore) -> int:
        return (await ForecastStore(store.engine).prune(NOW)).hours_deleted

    world["deleted"] = run_db(world["db"], prune)


def run_verify_job(world: dict[str, Any]) -> None:
    """Invoke the job through the Lambda handler, then read the file and the owner route."""
    world["result"] = world["module"].handler({"job": "verify"}, None)
    world["doc"] = json.loads((world["site"] / "verification.json").read_text())
    with signed_in_client(settings_for(world["db"], world["tmp"])) as client:
        world["api"] = client.get("/api/v1/verification")


@when("the verify job runs")
@when("the verify job runs over 90 days")
def verify(world: dict[str, Any]) -> None:
    run_verify_job(world)


def cells(world: dict[str, Any]) -> dict[tuple[str, str, int], dict[str, Any]]:
    return {(c["source"], c["model"], c["lead_h"]): c for c in world["doc"]["temperature"]}


@then(
    "verification.json has MAE and bias at 24, 48 and 72 h for each source and model, "
    "matching hand-computed values"
)
def check_scores(world: dict[str, Any]) -> None:
    got = cells(world)
    assert set(got) == {(s, m, lead) for (s, m) in ERRORS for lead in (24, 48, 72)}
    for (s, m), error in ERRORS.items():
        for lead in (24, 48, 72):
            errs = [error(t + timedelta(hours=lead)) for t in world["issues"]]
            cell = got[(s, m, lead)]
            assert cell["n"] == 72 and not cell["pending"]
            assert cell["mae_c"] == round(sum(abs(e) for e in errs) / 72, 2)
            assert cell["bias_c"] == round(sum(errs) / 72, 2)
    # gfs_hrrr (0.5) beats NWS (1.0) beats best_match (2.0) at every lead.
    for lead in (24, 48, 72):
        ranks = [got[(s, m, lead)]["rank"] for (s, m) in ERRORS]
        assert ranks == [2, 3, 1]
    assert world["doc"]["stations"] == ["KPAE"]
    assert world["doc"]["min_pairs"] == 24
    assert world["result"]["pairs"] == 3 * 3 * 72
    # The owner route serves the same stored run.
    assert world["api"].status_code == 200, world["api"].text
    api = world["api"].json()
    assert api["temperature"] == world["doc"]["temperature"]
    assert api["window"] == world["doc"]["window"]


@then("that cell is pending with n 10 and is not ranked")
def check_pending(world: dict[str, Any]) -> None:
    [cell] = world["doc"]["temperature"]
    assert (cell["model"], cell["lead_h"], cell["n"]) == ("gem_hrdps_continental", 72, 10)
    assert cell["pending"] is True and cell["rank"] is None
    assert cell["mae_c"] == 0.0 and cell["bias_c"] == 0.0


@then("their 24, 48 and 72 h hours are scored")
def check_pruned(world: dict[str, Any]) -> None:
    assert world["deleted"] > 0
    got = cells(world)
    assert set(got) == {("nws", "gridpoint", lead) for lead in (24, 48, 72)}
    assert all(c["n"] == 30 and c["rank"] == 1 for c in got.values())
    assert world["doc"]["window"]["days_with_pairs"] >= 2
