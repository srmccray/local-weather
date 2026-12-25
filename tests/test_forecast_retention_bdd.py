"""US-0034 scenarios: the prune job and the owner's storage report, through public frontdoors."""

from __future__ import annotations

import asyncio
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from typing import Any

from pytest_bdd import given, scenarios, then, when

from composition.jobs import run_job
from core.settings import Settings
from forecasts.retention import VERIFICATION_LEADS, lead_hours
from forecasts.store import ForecastStore
from forecasts.vintages import HOUR, ForecastHour, Vintage
from observations.store import ObservationStore
from tests.identity_sandbox import signed_in_client

scenarios("forecast_retention.feature")

#: NWS issues at odd minutes; leads round to the hour (``valid_at - issued_at``).
NOW = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
ISSUE_OFFSET = timedelta(minutes=26, seconds=52)


def settings_for(database_url: str) -> Settings:
    return Settings(
        _env_file=None, environment="test", provider_mode="fixtures", database_url=database_url
    )


def vintage(issued_at: datetime) -> Vintage:
    base = issued_at.replace(minute=0, second=0, microsecond=0)
    hours = tuple(ForecastHour(base + n * HOUR, temperature_c=float(n)) for n in range(1, 169))
    return Vintage("nws", "gridpoint", issued_at, issued_at, hours)


def store_vintages(settings: Settings, issued: Iterable[datetime]) -> None:
    async def go() -> None:
        store = ObservationStore.from_url(settings.database_url)
        try:
            forecasts = ForecastStore(store.engine)
            for at in issued:
                await forecasts.append(vintage(at))
        finally:
            await store.dispose()

    asyncio.run(go())


def stored_rows(settings: Settings) -> dict[datetime, list[datetime]]:
    """issued_at -> the valid_at of every stored hour, read through the store."""

    async def go() -> dict[datetime, list[datetime]]:
        store = ObservationStore.from_url(settings.database_url)
        try:
            vintages = await ForecastStore(store.engine).vintages("nws", "gridpoint")
            return {v.issued_at: [h.valid_at for h in v.hours] for v in vintages}
        finally:
            await store.dispose()

    return asyncio.run(go())


def hourly_issues(days: int, step: timedelta = HOUR) -> list[datetime]:
    start = NOW - timedelta(days=days) + ISSUE_OFFSET
    return [start + n * step for n in range(int(timedelta(days=days) / step))]


@given("45 days of hourly NWS vintages with 168 hours each", target_fixture="world")
def forty_five_days(database_url: str) -> dict[str, Any]:
    settings = settings_for(database_url)
    store_vintages(settings, hourly_issues(45))
    return {"settings": settings}


@given("vintages from the last 30 days", target_fixture="world")
def recent(database_url: str) -> dict[str, Any]:
    settings = settings_for(database_url)
    # Just inside the window when the job runs a moment later (the job uses the real clock).
    edge = datetime.now(UTC) - timedelta(days=30) + timedelta(minutes=5)
    issues = [edge, *hourly_issues(29, timedelta(hours=7))]
    store_vintages(settings, issues)
    return {"settings": settings, "before": stored_rows(settings)}


@given("the prune job has run", target_fixture="world")
def pruned(database_url: str) -> dict[str, Any]:
    settings = settings_for(database_url)
    store_vintages(settings, hourly_issues(40, timedelta(hours=6)))
    first = run_job(settings, {"job": "prune"})
    assert first["hours_deleted"] > 0
    return {"settings": settings}


@given("a signed-in owner", target_fixture="world")
def owner(database_url: str) -> dict[str, Any]:
    settings = settings_for(database_url)
    store_vintages(settings, [NOW - timedelta(days=40) + ISSUE_OFFSET, NOW - HOUR + ISSUE_OFFSET])
    return {"settings": settings}


@when("the prune job runs")
@when("it runs again at the same time")
def run_prune(world: dict[str, Any]) -> None:
    # The job uses the real clock; bracket it so the window edge is known exactly.
    world["before_run"] = datetime.now(UTC)
    world["result"] = run_job(world["settings"], {"job": "prune"})
    world["after_run"] = datetime.now(UTC)


@when("GET /api/v1/admin/storage is called")
def get_storage(world: dict[str, Any]) -> None:
    with signed_in_client(world["settings"]) as client:
        world["response"] = client.get("/api/v1/admin/storage")
        client.cookies.clear()
        world["anonymous"] = client.get("/api/v1/admin/storage")


@then("vintages older than 30 days keep only rows at the 7 verification lead times")
def check_compacted(world: dict[str, Any]) -> None:
    rows = stored_rows(world["settings"])
    old = {at: v for at, v in rows.items() if at < world["before_run"] - timedelta(days=30)}
    recent = {at: v for at, v in rows.items() if at >= world["after_run"] - timedelta(days=30)}
    assert len(old) + len(recent) == len(rows), "a vintage was issued during the run's edge"
    assert old and recent
    for issued_at, valid in old.items():
        assert sorted(lead_hours(issued_at, v) for v in valid) == sorted(VERIFICATION_LEADS)
    assert all(len(v) == 168 for v in recent.values())
    assert world["result"]["hours_deleted"] == len(old) * (168 - 7)
    assert world["result"]["vintages_deleted"] == 0 and len(rows) == 45 * 24


@then("their row count is unchanged")
def check_untouched(world: dict[str, Any]) -> None:
    assert stored_rows(world["settings"]) == world["before"]
    assert world["result"] == {
        "job": "prune",
        "status": "ok",
        "hours_deleted": 0,
        "vintages_deleted": 0,
        "water_levels_thinned": 0,
    }


@then("it deletes 0 rows")
def check_idempotent(world: dict[str, Any]) -> None:
    assert world["result"]["hours_deleted"] == 0 and world["result"]["vintages_deleted"] == 0


@then(
    "it lists row counts per table and the forecast rows inside and outside the window, "
    "and an anonymous call answers 401"
)
def check_storage(world: dict[str, Any]) -> None:
    response = world["response"]
    assert response.status_code == 200
    body = response.json()
    rows = {t["table"]: t["rows"] for t in body["tables"]}
    assert {"observations", "ingestion_runs", "forecast_vintages", "forecast_hours"} <= set(rows)
    assert rows["forecast_vintages"] == 2 and rows["forecast_hours"] == 2 * 168
    assert all(t["bytes"] is None for t in body["tables"])  # SQLite has no relation sizes
    assert body["window_days"] == 30
    assert (body["forecast_hours_in_window"], body["forecast_hours_outside_window"]) == (168, 168)
    assert world["anonymous"].status_code == 401
