"""US-0051 scenarios: history.json coverage and the HistoryOverdueDays metric."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from pytest_bdd import given, scenarios, then, when

from almanac.history import MODELLED, DailyRecord
from almanac.history_store import HistoryStore
from ingestion.archive import archive_from_url
from ingestion.collector import collect
from ingestion.publish import sink_from_url
from observations.store import ObservationStore
from tests.test_history_rollups_bdd import (
    OBSERVATIONS_ONLY,
    RUN_AT,
    settings_for,
    with_store,
)
from tests.test_lambda_entrypoint_bdd import load_handler

scenarios("history_coverage.feature")

ZONE = ZoneInfo("America/Los_Angeles")


def seed_era5(settings: Any, today: date, through_days_ago: int) -> None:
    """ERA5 for the whole 366-day window, up to ``through_days_ago`` before ``today``."""
    last = today - timedelta(days=through_days_ago)
    days = [today - timedelta(days=n) for n in range(365, through_days_ago - 1, -1)]
    era5 = [DailyRecord("era5", "era5:48.25,-122.50", d, MODELLED, 9.0, 3.0, 1.0) for d in days]

    async def work(store: ObservationStore) -> None:
        await HistoryStore(store.engine).record("era5", era5, last)

    with_store(settings, work)


@given("ERA5 through 5 days ago and observations only today", target_fixture="world")
def pending(database_url: str, tmp_path: Path) -> dict[str, Any]:
    settings = settings_for(database_url, tmp_path)
    today = RUN_AT.astimezone(ZONE).date()
    seed_era5(settings, today, 5)
    return {"settings": settings, "site": tmp_path / "site", "today": today}


@when("the history read model is published")
def published(world: dict[str, Any]) -> None:
    async def work(store: ObservationStore) -> Any:
        return await collect(
            world["settings"],
            store=store,
            archive=archive_from_url(world["settings"].archive_url),
            clock=lambda: RUN_AT,
            sources=OBSERVATIONS_ONLY,
            read_models=sink_from_url(f"file://{world['site']}"),
        )

    world["summary"] = with_store(world["settings"], work)


@then("coverage lists the gap days as missing and none as overdue")
def check_pending(world: dict[str, Any]) -> None:
    doc = json.loads((world["site"] / "history.json").read_text())
    today: date = world["today"]
    gap = [str(today - timedelta(days=n)) for n in range(4, 0, -1)]
    assert doc["coverage"] == {
        "missing": gap,
        "overdue": [],
        "era5_through": str(today - timedelta(days=5)),
    }
    # Today's observations are still filling: shown, never counted as missing.
    assert doc["days"][-1]["sources"]["temperature"]["source"] == "nws-observed"
    assert world["summary"].history_overdue_days == 0


@given("ERA5 through 12 days ago and no observations for those days", target_fixture="world")
def stalled(monkeypatch: pytest.MonkeyPatch, database_url: str, tmp_path: Path) -> dict[str, Any]:
    site = tmp_path / "site"
    monkeypatch.setenv("READ_MODEL_URL", f"file://{site}")
    module = load_handler(monkeypatch, database_url)
    today = datetime.now(UTC).astimezone(ZONE).date()
    seed_era5(settings_for(database_url, tmp_path), today, 12)
    return {"module": module, "site": site, "today": today}


@when("a collector run finishes")
def run_job(world: dict[str, Any], capsys: pytest.CaptureFixture[str]) -> None:
    world["module"].handler({"job": "collect"}, None)
    lines = [line for line in capsys.readouterr().out.splitlines() if '"_aws"' in line]
    assert len(lines) == 1, lines
    world["emf"] = json.loads(lines[0])


@then("coverage lists 5 overdue days and the EMF line reports HistoryOverdueDays 5")
def check_overdue(world: dict[str, Any]) -> None:
    coverage = json.loads((world["site"] / "history.json").read_text())["coverage"]
    today: date = world["today"]
    assert coverage["overdue"] == [str(today - timedelta(days=n)) for n in range(11, 6, -1)]
    assert coverage["era5_through"] == str(today - timedelta(days=12))
    emf = world["emf"]
    assert emf["HistoryOverdueDays"] == 5
    names = [m["Name"] for m in emf["_aws"]["CloudWatchMetrics"][0]["Metrics"]]
    assert names[-1] == "HistoryOverdueDays"
