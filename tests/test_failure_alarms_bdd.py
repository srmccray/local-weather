"""US-0110 scenarios: failure alarms through collect() with a recording sink (ADR-0033 §5)."""

from __future__ import annotations

import asyncio
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, scenarios, then, when

from core.settings import Settings
from ingestion.archive import archive_from_url
from ingestion.collector import CollectSummary, collect
from ingestion.scheduler_policy import SOURCES
from observations.store import ObservationStore
from providers.retry_policy import RunBudget
from tests.test_retries_bdd import Clock, ScriptedTransport

scenarios("failure_alarms.feature")

START = datetime(2026, 12, 25, 16, 0, tzinfo=UTC)
MARINE = "nws-marine"
MARINE_SOURCE = next(s for s in SOURCES if s.name == MARINE)


class RecordingSink:
    def __init__(self, broken: bool = False) -> None:
        self.sent: list[str] = []
        self.broken = broken

    def send(self, message: str) -> None:
        if self.broken:
            raise ConnectionError("sns unreachable")
        self.sent.append(message)


@given("a migrated database and a recording alarm sink", target_fixture="world")
def world(database_url: str, tmp_path: Path) -> dict[str, Any]:
    settings = Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=database_url,
        archive_url=f"file://{tmp_path / 'archive'}",
    )
    return {"settings": settings, "sink": RecordingSink(), "runs": 0}


def run(world: dict[str, Any], failing: bool) -> CollectSummary:
    """One nws-marine run, a cadence after the last, failing every request with 503."""
    settings: Settings = world["settings"]
    when = START + MARINE_SOURCE.cadence * world["runs"]
    world["runs"] += 1
    transport = ScriptedTransport([(503, {})] * 1000, re.compile("^/")) if failing else None
    clock = Clock()

    async def go() -> CollectSummary:
        store = ObservationStore.from_url(settings.database_url, clock=lambda: when)
        try:
            return await collect(
                settings,
                store=store,
                archive=archive_from_url(settings.archive_url),
                transport=transport,
                clock=lambda: when,
                sources=(MARINE_SOURCE,),
                budget=RunBudget(deadline=60.0, sleep=clock.sleep, clock=clock, rand=lambda: 0.5),
                alarms=world["sink"],
            )
        finally:
            await store.dispose()

    summary = asyncio.run(go())
    assert next(o.status for o in summary.outcomes if o.source == MARINE) == (
        "failed" if failing else "ok"
    )
    return summary


@given("the alarm sink is down")
def sink_down(world: dict[str, Any], capsys: pytest.CaptureFixture[str]) -> None:
    world["sink"] = RecordingSink(broken=True)
    world["capsys"] = capsys


@given("nws-marine has failed two runs in a row")
def failed_twice(world: dict[str, Any]) -> None:
    run(world, failing=True)
    run(world, failing=True)


@given("nws-marine has failed three runs in a row")
def failed_three_times(world: dict[str, Any]) -> None:
    for _ in range(3):
        run(world, failing=True)
    assert len(world["sink"].sent) == 1


@when("nws-marine fails twice")
def fails_twice(world: dict[str, Any]) -> None:
    failed_twice(world)


@when("its third run fails with a 503", target_fixture="summary")
@when("its fourth run fails with a 503", target_fixture="summary")
def fails_again(world: dict[str, Any]) -> CollectSummary:
    return run(world, failing=True)


@when("its next run succeeds")
def succeeds(world: dict[str, Any]) -> None:
    run(world, failing=False)


@then("one alarm names nws-marine, transient and 503")
def one_alarm(world: dict[str, Any]) -> None:
    assert world["sink"].sent == ["nws-marine failed 3 runs in a row (transient, 503)"]


@then("no alarm was sent")
def no_alarm(world: dict[str, Any]) -> None:
    assert world["sink"].sent == []


@then("only the first alarm was sent")
def only_first(world: dict[str, Any]) -> None:
    one_alarm(world)


@then("the last alarm says nws-marine recovered")
def recovered(world: dict[str, Any]) -> None:
    assert world["sink"].sent[-1] == "nws-marine recovered"
    assert len(world["sink"].sent) == 2


@then("a later success sends nothing more")
def later_success(world: dict[str, Any]) -> None:
    run(world, failing=False)
    assert len(world["sink"].sent) == 2


@then("the run still reports nws-marine failed")
def still_failed(world: dict[str, Any], summary: CollectSummary) -> None:
    assert next(o.status for o in summary.outcomes if o.source == MARINE) == "failed"
    out = world["capsys"].readouterr().out
    assert "alarm not sent for nws-marine: ConnectionError" in out
    assert "sns unreachable" not in out
