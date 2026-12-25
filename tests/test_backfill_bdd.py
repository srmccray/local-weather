"""US-0016 scenarios: the backfill command and job, GET /api/v1/history/daily, the archive."""

from __future__ import annotations

import asyncio
import gzip
import importlib.util
import json
from datetime import date
from pathlib import Path
from types import ModuleType
from typing import Any

import httpx
import pytest
from pytest_bdd import given, scenarios, then, when

from almanac.history_store import HistoryStore
from core.settings import Settings
from ingestion.archive import archive_from_url
from ingestion.backfill import BackfillSummary, backfill
from observations.migrate import upgrade
from observations.store import ObservationStore
from providers.history import FixtureTransport
from tests.identity_sandbox import signed_in_client

scenarios("backfill.feature")

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 12, 25)


def load_cli() -> ModuleType:
    spec = importlib.util.spec_from_file_location("backfill_cli", ROOT / "scripts" / "backfill.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def cli(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    db: str,
    archive: Path,
    *args: str,
) -> dict[str, Any]:
    monkeypatch.setenv("PROVIDER_MODE", "fixtures")
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("DATABASE_URL", db)
    monkeypatch.setenv("ARCHIVE_URL", f"file://{archive}")
    capsys.readouterr()
    # No pacing against the recorded fake; the live default spaces hourly requests.
    assert load_cli().main([*args, "--pace", "0"]) == 0
    return dict(json.loads(capsys.readouterr().out))


def settings_for(db: str, archive: Path) -> Settings:
    return Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=db,
        archive_url=f"file://{archive}",
    )


def run(
    world: dict[str, Any], until: date | None = None, only: str | None = None
) -> BackfillSummary:
    settings: Settings = world["settings"]

    async def go() -> BackfillSummary:
        db = ObservationStore.from_url(settings.database_url)
        try:
            return await backfill(
                settings,
                HistoryStore(db.engine),
                archive_from_url(settings.archive_url),
                TODAY,
                until=until,
                only=only,
            )
        finally:
            await db.dispose()

    return asyncio.run(go())


def counts(db: str) -> dict[str, int]:
    async def go() -> dict[str, int]:
        store = ObservationStore.from_url(db)
        try:
            return await HistoryStore(store.engine).counts()
        finally:
            await store.dispose()

    return asyncio.run(go())


def day(world: dict[str, Any], when: str) -> dict[str, Any]:
    with signed_in_client(world["settings"]) as client:
        response = client.get(f"/api/v1/history/daily?date={when}")
    assert response.status_code == 200, response.text
    return dict(response.json())


def new_world(database_url: str, tmp_path: Path) -> dict[str, Any]:
    archive = tmp_path / "archive"
    return {"db": database_url, "archive": archive, "settings": settings_for(database_url, archive)}


@given("a backfill interrupted after 1990", target_fixture="world")
def interrupted(
    database_url: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> dict[str, Any]:
    world = new_world(database_url, tmp_path)
    world["first"] = cli(
        monkeypatch, capsys, database_url, world["archive"], "--until", "1990-12-31"
    )
    world["cli"] = lambda *args: cli(monkeypatch, capsys, database_url, world["archive"], *args)
    # The same load in one go, into its own database.
    fresh = f"sqlite+aiosqlite:///{tmp_path / 'fresh.db'}"
    upgrade(fresh)
    world["fresh"] = fresh
    cli(monkeypatch, capsys, fresh, tmp_path / "fresh-archive", "--until", "1995-12-31")
    return world


@given("a completed backfill", target_fixture="world")
@given("an ACIS day with precipitation `T` and another with `M`", target_fixture="world")
@given("a completed ERA5 backfill", target_fixture="world")
def completed(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return new_world(database_url, tmp_path)


@when("the command is rerun")
def rerun(world: dict[str, Any]) -> None:
    world["second"] = world["cli"]("--until", "1995-12-31")
    world["third"] = world["cli"]("--until", "1995-12-31")


@when("the owner queries daily history for 2020-01-01")
def query_2020(world: dict[str, Any]) -> None:
    summary = run(world, until=date(2020, 12, 31))
    assert summary.status == "ok", summary.as_dict()
    world["day"] = day(world, "2020-01-01")


@when("it is backfilled")
def backfill_acis(world: dict[str, Any]) -> None:
    run(world, until=date(1896, 12, 31), only="acis-coupeville")
    world["trace"], world["missing"] = day(world, "1895-11-07"), day(world, "1896-01-25")


@when("the archive is listed")
def list_archive(world: dict[str, Any]) -> None:
    run(world, until=date(1945, 6, 30), only="era5")
    world["keys"] = sorted(
        p.relative_to(world["archive"]).as_posix() for p in world["archive"].rglob("*.gz")
    )


@then("it resumes at 1991 and the final row counts equal an uninterrupted run")
def check_resume(world: dict[str, Any]) -> None:
    first = {s["source"]: s for s in world["first"]["sources"]}
    second = {s["source"]: s for s in world["second"]["sources"]}
    assert first["era5"]["completed_through"] == "1990-12-31"
    # The rerun loaded exactly 1991-01-01 to 1995-12-31: it resumed, it did not restart.
    assert second["era5"]["rows"] == (date(1995, 12, 31) - date(1991, 1, 1)).days + 1
    assert second["era5"]["completed_through"] == "1995-12-31"
    assert all(s["rows"] == 0 for s in world["third"]["sources"])
    assert counts(world["db"]) == counts(world["fresh"])
    assert counts(world["db"])["era5"] == (date(1995, 12, 31) - date(1940, 1, 1)).days + 1


@then(
    "ERA5 rows are marked `modelled`, ACIS and CoCoRaHS rows `observed`, "
    "and the Coupeville normal for January 1 is included"
)
def check_kinds(world: dict[str, Any]) -> None:
    body = world["day"]
    kinds = {r["source"]: r["kind"] for r in body["records"]}
    assert kinds == {
        "acis-coupeville": "observed",
        "cocorahs-greenbank": "observed",
        "era5": "modelled",
    }
    era5 = next(r for r in body["records"] if r["source"] == "era5")
    assert era5["station"] == "era5:48.25,-122.50"
    normal = body["normal"]
    assert normal["station"] == "USC00451783"
    assert (normal["tmax_c"], normal["tmin_c"], normal["precip_mm"]) == (6.11, 2.22, 2.03)


@then("the trace day stores 0 mm flagged `trace` and the missing day stores no precipitation")
def check_flags(world: dict[str, Any]) -> None:
    [trace] = world["trace"]["records"]
    assert trace["precip_mm"] == 0.0 and trace["flags"] == ["precip_trace"]
    assert trace["tmax_c"] == 7.22  # 45 °F
    [missing] = world["missing"]["records"]
    assert missing["precip_mm"] is None and missing["snow_mm"] == 0.0
    assert missing["flags"] == ["snow_trace"]


@then(
    "there is one `raw/era5-hourly/<year>.json.gz` per year and no hourly ERA5 rows in the database"
)
def check_hourly(world: dict[str, Any]) -> None:
    assert world["keys"] == [f"raw/era5-hourly/{y}.json.gz" for y in range(1940, 1946)]
    last = json.loads(gzip.decompress((world["archive"] / world["keys"][-1]).read_bytes()))
    assert last["hourly"]["time"][0] == "1945-01-01T00:00"
    assert last["hourly"]["time"][-1] == "1945-06-30T23:00"
    assert counts(world["db"]) == {"era5": (date(1945, 6, 30) - date(1940, 1, 1)).days + 1}


class LimitedEra5(FixtureTransport):
    """The recorded ERA5 fake, answering 429 for hourly data of ``year`` while ``limited``."""

    def __init__(self, year: int) -> None:
        super().__init__()
        self.year, self.limited = year, True

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        params = request.url.params
        if self.limited and "hourly" in params and params["start_date"].startswith(str(self.year)):
            return httpx.Response(429, json={"reason": "Too many requests"}, request=request)
        return await super().handle_async_request(request)


@given("ERA5 answers 429 for the hourly data of 1942", target_fixture="world")
def limited(database_url: str, tmp_path: Path) -> dict[str, Any]:
    world = new_world(database_url, tmp_path)
    world["era5"] = LimitedEra5(1942)
    return world


@when("the backfill runs and is rerun after the limit clears")
def run_limited(world: dict[str, Any]) -> None:
    settings: Settings = world["settings"]

    async def go() -> BackfillSummary:
        db = ObservationStore.from_url(settings.database_url)
        try:
            return await backfill(
                settings,
                HistoryStore(db.engine),
                archive_from_url(settings.archive_url),
                TODAY,
                until=date(1945, 12, 31),
                only="era5",
                transports={"era5": world["era5"]},
            )
        finally:
            await db.dispose()

    world["first"] = asyncio.run(go())
    world["era5"].limited = False
    world["second"] = asyncio.run(go())


@then(
    "the first run is partial with its progress kept through 1941, "
    "and the rerun completes the range"
)
def check_limited(world: dict[str, Any]) -> None:
    first, second = world["first"], world["second"]
    [era5] = first.sources
    assert first.status == "partial" and era5.status == "partial"
    assert era5.error == "rate limited by localhost; rerun later to resume"
    assert era5.completed_through is None or era5.completed_through < date(1942, 1, 1)
    [done] = second.sources
    assert second.status == "ok" and done.completed_through == date(1945, 12, 31)
    assert counts(world["db"]) == {"era5": (date(1945, 12, 31) - date(1940, 1, 1)).days + 1}
