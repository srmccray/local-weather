"""US-0107 scenarios: retries through collect() with fake transports (ADR-0020, ADR-0033)."""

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
from observations.store import ObservationStore
from providers.nws import FixtureTransport
from providers.retry_policy import RunBudget

scenarios("retries.feature")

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
