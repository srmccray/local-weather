"""US-0107, US-0108 and US-0109 scenarios: retries, the classified ledger and the catch-up,
through collect() with fake transports (ADR-0020, ADR-0033)."""

from __future__ import annotations

import asyncio
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
from pytest_bdd import given, parsers, scenarios, then, when

from core.settings import Settings
from ingestion.archive import archive_from_url
from ingestion.collector import CollectSummary, collect
from ingestion.publish import sink_from_url
from ingestion.scheduler_policy import SOURCES
from observations.store import ObservationStore, RunEntry
from providers.nws import FixtureTransport
from providers.retry_policy import RunBudget
from tests.identity_sandbox import signed_in_client

scenarios("retries.feature", "run_ledger.feature", "catch_up.feature")

RUN_AT = datetime(2026, 12, 25, 16, 0, tzinfo=UTC)
GRIDPOINT = re.compile(r"/gridpoints/[A-Z]+/\d+,\d+$")


class ScriptedTransport(FixtureTransport):
    """The recorded NWS fake, except matching requests first get the scripted answers."""

    def __init__(self, answers: list[tuple[int, dict[str, str]]], match: re.Pattern[str]) -> None:
        super().__init__()
        self.answers = answers
        self.match = match
        self.hits = 0

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if self.match.search(request.url.path):
            self.hits += 1
            if self.answers:
                status, headers = self.answers.pop(0)
                return httpx.Response(status, headers=headers, request=request)
        return await super().handle_async_request(request)


class RecordingS3:
    def __init__(self) -> None:
        self.puts: list[str] = []

    def put_object(self, **kwargs: Any) -> None:
        self.puts.append(kwargs["Key"])


class RecordingCloudFront:
    def create_invalidation(self, **kwargs: Any) -> None:
        return None


class Clock:
    """A budget's clock and sleep: sleeping moves the clock, so nothing really waits."""

    def __init__(self) -> None:
        self.now = 0.0
        self.slept: list[float] = []

    def __call__(self) -> float:
        return self.now

    async def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds


@given("a migrated database and an empty archive for retries", target_fixture="world")
def world(database_url: str, tmp_path: Path) -> dict[str, Any]:
    settings = Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=database_url,
        archive_url=f"file://{tmp_path / 'archive'}",
    )
    clock = Clock()
    budget = RunBudget(deadline=60.0, sleep=clock.sleep, clock=clock, rand=lambda: 0.5)
    return {"settings": settings, "clock": clock, "budget": budget, "transport": None}


def script(world: dict[str, Any], answers: list[tuple[int, dict[str, str]]]) -> None:
    world["transport"] = ScriptedTransport(answers, GRIDPOINT)


@given("the NWS gridpoint answers 502 once and then 200")
def gridpoint_502_once(world: dict[str, Any]) -> None:
    script(world, [(502, {})])


@given("the NWS gridpoint answers 404")
def gridpoint_404(world: dict[str, Any]) -> None:
    script(world, [(404, {})] * 3)


@given("the NWS gridpoint answers 503 with Retry-After 3 once and then 200")
def gridpoint_retry_after(world: dict[str, Any]) -> None:
    script(world, [(503, {"Retry-After": "3"})])


@given("the run budget is spent")
def budget_spent(world: dict[str, Any]) -> None:
    world["budget"].deadline = -1.0


def run(world: dict[str, Any], when: datetime, names: set[str], **extra: Any) -> CollectSummary:
    settings: Settings = world["settings"]

    async def go() -> CollectSummary:
        store = ObservationStore.from_url(settings.database_url, clock=lambda: when)
        try:
            return await collect(
                settings,
                store=store,
                archive=archive_from_url(settings.archive_url),
                transport=world["transport"],
                clock=lambda: when,
                sources=tuple(s for s in SOURCES if s.name in names),
                budget=world["budget"],
                **extra,
            )
        finally:
            await store.dispose()

    return asyncio.run(go())


@when("the collector runs the NWS forecast", target_fixture="summary")
def run_forecast(world: dict[str, Any]) -> CollectSummary:
    return run(world, RUN_AT, {"nws-forecast"})


def status(summary: CollectSummary, source: str) -> str:
    return next(o.status for o in summary.outcomes if o.source == source)


@then("the nws-forecast run succeeded")
def succeeded(summary: CollectSummary) -> None:
    assert status(summary, "nws-forecast") in {"ok", "partial"}


@then("the nws-forecast run failed")
def failed(summary: CollectSummary) -> None:
    assert status(summary, "nws-forecast") == "failed"


@then(parsers.parse("the gridpoint was requested {n:d} times"))
def requested(world: dict[str, Any], n: int) -> None:
    assert world["transport"].hits == n


@then(parsers.parse("the run waited {seconds:d} seconds"))
def waited(world: dict[str, Any], seconds: int) -> None:
    assert world["clock"].slept == [float(seconds)]


@given("the collector has published once")
def published_once(world: dict[str, Any]) -> None:
    s3 = RecordingS3()
    world["s3"] = s3
    sink = sink_from_url(
        "s3://site-bucket/data", "DIST123", s3=s3, cloudfront=RecordingCloudFront()
    )
    world["sink"] = sink
    first = run(world, RUN_AT, {"nws-observations"}, read_models=sink)
    assert first.published, "the first run publishes the read models"
    world["writes_before"] = len(s3.puts)


@given("every NWS request answers 502")
def every_502(world: dict[str, Any]) -> None:
    world["transport"] = ScriptedTransport([(502, {})] * 1000, re.compile(r"^/"))


@when("the collector runs again an hour later", target_fixture="summary")
def run_again(world: dict[str, Any]) -> CollectSummary:
    return run(world, RUN_AT + timedelta(hours=1), {"nws-observations"}, read_models=world["sink"])


@then("no read model was written by that run")
def nothing_written(world: dict[str, Any], summary: CollectSummary) -> None:
    assert status(summary, "nws-observations") == "failed"
    assert summary.published == ()
    assert len(world["s3"].puts) == world["writes_before"]


# US-0108: the classified ledger.
NWS = {"nws-observations", "nws-forecast", "nws-alerts", "nws-marine"}


def runs(world: dict[str, Any]) -> list[RunEntry]:
    async def go() -> list[RunEntry]:
        store = ObservationStore.from_url(world["settings"].database_url)
        try:
            return await store.recent_runs(50)
        finally:
            await store.dispose()

    return asyncio.run(go())


def newest(world: dict[str, Any], provider: str) -> RunEntry:
    return next(r for r in runs(world) if r.provider == provider)


@when("the collector runs every NWS source", target_fixture="summary")
def run_nws(world: dict[str, Any]) -> CollectSummary:
    return run(world, RUN_AT, NWS)


@then(
    parsers.parse(
        "the newest nws-forecast ledger row succeeded with {attempts:d} attempts"
        " and status {status:d}"
    )
)
def succeeded_row(world: dict[str, Any], attempts: int, status: int) -> None:
    row = newest(world, "nws-forecast")
    assert (row.status, row.attempts, row.http_status, row.error_class) == (
        "succeeded",
        attempts,
        status,
        None,
    )


@then(
    parsers.re(
        r"the newest nws-forecast ledger row failed as (?P<cls>\w+) with status (?P<status>\d+)"
        r" and (?P<attempts>\d+) attempts?"
    )
)
def failed_row(world: dict[str, Any], cls: str, status: str, attempts: str) -> None:
    row = newest(world, "nws-forecast")
    assert (row.status, row.error_class, row.http_status, row.attempts) == (
        "failed",
        cls,
        int(status),
        int(attempts),
    )
    assert row.error == f"HTTPStatusError {status}"


@then("the coverage grid counts that hour of nws-forecast as recovered")
def recovered_in_grid(world: dict[str, Any]) -> None:
    assert forecast_hours(world) == [("16:00", {"recovered": 1})]


@then("coverage counts a failure and a success in that hour of nws-forecast")
def caught_up_in_grid(world: dict[str, Any]) -> None:
    # The explorer grid shows such an hour as recovered (coverage.ts, TASK-0108).
    assert forecast_hours(world) == [("16:00", {"failed": 1, "succeeded": 1})]


def forecast_hours(world: dict[str, Any]) -> list[tuple[str, dict[str, int]]]:
    """nws-forecast's coverage cells that held runs on RUN_AT's day, from /api/v1/coverage."""
    day = RUN_AT.replace(hour=0)
    params = {"from": day.isoformat(), "to": (day + timedelta(hours=23)).isoformat()}
    with signed_in_client(world["settings"]) as client:
        response = client.get("/api/v1/coverage", params=params)
    assert response.status_code == 200
    forecast = next(p for p in response.json()["providers"] if p["provider"] == "nws-forecast")
    return [(c["t"][11:16], c["counts"]) for c in forecast["hours"] if c["counts"]]


@then("no ledger error contains a URL or a query")
def no_urls(world: dict[str, Any]) -> None:
    errors = [r.error for r in runs(world) if r.error]
    assert errors, "the NWS sources failed"
    for error in errors:
        assert "://" not in error and "?" not in error and "gridpoints" not in error


# US-0109: the :05 catch-up.
CATCH_UP_AT = RUN_AT + timedelta(minutes=5)
FORECAST = {"nws-forecast"}


@given("the NWS forecast failed at the top of the hour")
def forecast_failed(world: dict[str, Any]) -> None:
    every_502(world)
    assert status(run(world, RUN_AT, FORECAST), "nws-forecast") == "failed"
    world["transport"] = None


@given("the NWS forecast succeeded at the top of the hour")
def forecast_succeeded(world: dict[str, Any]) -> None:
    assert status(run(world, RUN_AT, FORECAST), "nws-forecast") == "ok"


@given("the catch-up ran at five past")
def catch_up_ran(world: dict[str, Any]) -> None:
    assert status(run(world, CATCH_UP_AT, FORECAST, catch_up=True), "nws-forecast") == "ok"


@when("the catch-up runs at five past", target_fixture="summary")
def run_catch_up(world: dict[str, Any]) -> CollectSummary:
    return run(world, CATCH_UP_AT, FORECAST, catch_up=True)


@when("the collector runs the NWS forecast an hour after the failure", target_fixture="summary")
def run_next_hour(world: dict[str, Any]) -> CollectSummary:
    return run(world, RUN_AT + timedelta(hours=1), FORECAST)


@then("the NWS forecast ran in the catch-up and succeeded")
def caught_up(summary: CollectSummary) -> None:
    assert summary.catch_up and summary.as_dict()["catch_up"] is True
    assert status(summary, "nws-forecast") == "ok"


@then("the catch-up skipped the NWS forecast")
def catch_up_skipped(summary: CollectSummary) -> None:
    assert summary.catch_up
    assert status(summary, "nws-forecast") == "skipped"


@then("the NWS forecast ran on the hour and succeeded")
def ran_on_the_hour(summary: CollectSummary) -> None:
    assert not summary.catch_up and "catch_up" not in summary.as_dict()
    assert status(summary, "nws-forecast") == "ok"
