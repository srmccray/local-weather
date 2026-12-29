"""US-0122 scenarios: the SWPC Kp source through collect() and GET /api/v1/freshness."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime, timedelta
from importlib.resources import files
from pathlib import Path
from typing import Any

import httpx
from pytest_bdd import given, parsers, scenarios, then, when

from almanac.kp_store import KpStore
from core.settings import Settings
from ingestion.archive import archive_from_url
from ingestion.collector import collect
from ingestion.scheduler_policy import SOURCES
from observations.store import ObservationStore
from providers.retry_policy import RunBudget
from providers.swpc import FixtureTransport
from tests.identity_sandbox import signed_in_client

scenarios("kp_forecast.feature")

RUN_AT = datetime(2026, 12, 28, 21, 0, tzinfo=UTC)
KP_ONLY = tuple(s for s in SOURCES if s.name == "swpc-kp")
RECORDED = json.loads((files("providers") / "fixtures" / "swpc" / "kp_forecast.json").read_text())


class Scripted(FixtureTransport):
    """The recorded SWPC fake; the first requests get the scripted statuses."""

    def __init__(self, statuses: list[int], body: Any = None) -> None:
        super().__init__(body)
        self.statuses = statuses

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if self.statuses:
            self.requests.append(request)
            return httpx.Response(self.statuses.pop(0), request=request)
        return await super().handle_async_request(request)


def new_world(database_url: str, tmp_path: Path, transport: Scripted) -> dict[str, Any]:
    settings = Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=database_url,
        archive_url=f"file://{tmp_path / 'archive'}",
    )
    return {"settings": settings, "transport": transport, "runs": []}


def run(world: dict[str, Any], at: datetime) -> None:
    settings: Settings = world["settings"]

    async def go() -> None:
        store = ObservationStore.from_url(settings.database_url, clock=lambda: at)
        slept: list[float] = []

        async def sleep(seconds: float) -> None:
            slept.append(seconds)

        budget = RunBudget(deadline=60.0, sleep=sleep, clock=lambda: 0.0, rand=lambda: 0.5)
        try:
            summary = await collect(
                settings,
                store=store,
                archive=archive_from_url(settings.archive_url),
                clock=lambda: at,
                sources=KP_ONLY,
                transports={"swpc": world["transport"]},
                budget=budget,
            )
            world["runs"].append(summary)
            world["stored"] = await KpStore(store.engine).between(
                datetime(2026, 1, 1, tzinfo=UTC), datetime(2028, 1, 1, tzinfo=UTC)
            )
        finally:
            await store.dispose()

    asyncio.run(go())


@given("the recorded SWPC Kp forecast", target_fixture="world")
def recorded(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return new_world(database_url, tmp_path, Scripted([]))


@given("SWPC answers 502 once and then the recorded forecast", target_fixture="world")
def flaky(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return new_world(database_url, tmp_path, Scripted([502]))


@given("SWPC answers with rows that are all malformed", target_fixture="world")
def malformed(database_url: str, tmp_path: Path) -> dict[str, Any]:
    rows = [
        {"time_tag": "yesterday", "kp": 3, "observed": "observed"},
        {"time_tag": "2026-12-28T01:00:00", "kp": 3, "observed": "observed"},
        {"time_tag": "2026-12-28T03:00:00", "kp": 12, "observed": "predicted"},
        {"time_tag": "2026-12-28T06:00:00", "kp": 2, "observed": "guessed"},
    ]
    return new_world(database_url, tmp_path, Scripted([], rows))


@when("the collector runs and the Kp source is due")
def collector_runs(world: dict[str, Any]) -> None:
    run(world, RUN_AT)


@then("each 3-hour period is stored with its Kp and kind")
def check_stored(world: dict[str, Any]) -> None:
    [summary] = world["runs"]
    [outcome] = summary.outcomes
    assert (outcome.source, outcome.status, outcome.inserted) == ("swpc-kp", "ok", len(RECORDED))
    stored = world["stored"]
    expected = [
        (datetime.fromisoformat(r["time_tag"]).replace(tzinfo=UTC), r["kp"], r["observed"])
        for r in RECORDED
    ]
    assert [(k.start, k.kp, k.kind) for k in stored] == expected
    assert {k.kind for k in stored} == {"observed", "estimated", "predicted"}
    with signed_in_client(world["settings"], clock=lambda: RUN_AT) as client:
        sources = client.get("/api/v1/freshness").json()
    [kp] = [s for s in sources if s["source"] == "swpc-kp"]
    assert kp["status"] == "fresh"


@then("the source is not fetched again for 3 hours")
def check_cadence(world: dict[str, Any]) -> None:
    run(world, RUN_AT + timedelta(hours=2))
    assert world["runs"][-1].outcomes[0].status == "skipped"
    assert len(world["transport"].requests) == 1
    run(world, RUN_AT + timedelta(hours=3))
    assert world["runs"][-1].outcomes[0].status == "ok"
    assert world["runs"][-1].outcomes[0].inserted == 0
    assert len(world["transport"].requests) == 2


@then(parsers.parse("the swpc-kp run succeeded after {count:d} requests"))
def check_retried(world: dict[str, Any], count: int) -> None:
    assert world["runs"][0].outcomes[0].status == "ok"
    assert len(world["transport"].requests) == count
    assert len(world["stored"]) == len(RECORDED)


@then("the swpc-kp run failed and nothing is stored")
def check_failed(world: dict[str, Any]) -> None:
    outcome = world["runs"][0].outcomes[0]
    # Errors are reported by class only, never by message.
    assert (outcome.status, outcome.error) == ("failed", "ValueError")
    assert world["stored"] == []
