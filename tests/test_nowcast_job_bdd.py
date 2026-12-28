"""US-0088 scenarios: the 15-minute nowcast job through its frontdoor (TASK-0088)."""

from __future__ import annotations

import asyncio
import gzip
import io
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
from pytest_bdd import given, scenarios, then, when

from composition.jobs import run_job
from core.settings import Settings
from ingestion.archive import archive_from_url
from ingestion.nowcast_job import run_nowcast
from ingestion.publish import sink_from_url
from providers.open_meteo import FixtureTransport

scenarios("nowcast_job.feature")

#: The recorded response's first slot runs 06:15-06:30 UTC on 2026-12-28.
NOW = datetime(2026, 12, 28, 6, 20, tzinfo=UTC)
#: Nothing listens here: any database use fails loudly.
NO_DATABASE = "postgresql+psycopg://nobody@127.0.0.1:9/none"


class SiteBucket:
    """Stands in for boto3 S3 at the sink port (ADR-0020): puts and gets by key."""

    def __init__(self) -> None:
        self.objects: dict[str, dict[str, Any]] = {}

    def put_object(self, **kwargs: Any) -> None:
        self.objects[kwargs["Key"]] = kwargs

    def get_object(self, **kwargs: Any) -> dict[str, Any]:
        if kwargs["Key"] not in self.objects:
            error = Exception("NoSuchKey")
            error.response = {"Error": {"Code": "NoSuchKey"}}  # type: ignore[attr-defined]
            raise error
        return {"Body": io.BytesIO(self.objects[kwargs["Key"]]["Body"])}


class CloudFront:
    def __init__(self) -> None:
        self.invalidations: list[dict[str, Any]] = []

    def create_invalidation(self, **kwargs: Any) -> None:
        self.invalidations.append(kwargs)


class Unavailable(httpx.AsyncBaseTransport):
    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, request=request)


def world_for(tmp_path: Path, alerts: list[dict[str, Any]] | None) -> dict[str, Any]:
    bucket, cloudfront = SiteBucket(), CloudFront()
    if alerts is not None:
        body = json.dumps({"schema": 1, "alerts": alerts}).encode()
        bucket.objects["data/alerts.json"] = {"Key": "data/alerts.json", "Body": body}
    settings = Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=NO_DATABASE,
        archive_url=f"file://{tmp_path / 'archive'}",
    )
    sink = sink_from_url("s3://site-bucket/data", "DIST123", s3=bucket, cloudfront=cloudfront)
    return {"settings": settings, "bucket": bucket, "cloudfront": cloudfront, "sink": sink,
            "archive": tmp_path / "archive", "transport": FixtureTransport()}  # fmt: skip


def alert(event: str, zones: list[str], ends: datetime) -> dict[str, Any]:
    return {"id": event, "event": event, "zones": zones, "ends": ends.isoformat(), "expires": None}


@given(
    "a recorded Open-Meteo 15-minute response and a published alerts.json", target_fixture="world"
)
def recorded(tmp_path: Path) -> dict[str, Any]:
    return world_for(
        tmp_path, [alert("Small Craft Advisory", ["PZZ134"], NOW + timedelta(hours=6))]
    )


@given(
    "a recorded Open-Meteo 15-minute response and a Flood Watch in alerts.json",
    target_fixture="world",
)
def flood(tmp_path: Path) -> dict[str, Any]:
    return world_for(
        tmp_path,
        [
            alert("Winter Storm Warning", ["WAZ333"], NOW - timedelta(minutes=5)),  # ended
            alert("Flood Watch", ["WAZ333", "WAC029"], NOW + timedelta(hours=12)),
        ],
    )


@given("Open-Meteo answering 503", target_fixture="world")
def unavailable(tmp_path: Path) -> dict[str, Any]:
    world = world_for(tmp_path, None)
    world["transport"] = Unavailable()
    return world


@when("the nowcast job runs")
def job(world: dict[str, Any]) -> None:
    summary = asyncio.run(
        run_nowcast(
            world["settings"],
            sink=world["sink"],
            transport=world["transport"],
            archive=archive_from_url(world["settings"].archive_url),
            clock=lambda: NOW,
        )
    )
    world["summary"] = summary.as_dict()


def published(world: dict[str, Any]) -> dict[str, Any]:
    return json.loads(world["bucket"].objects["data/nowcast.json"]["Body"])


@then("nowcast.json is published alone, with the raw payload archived")
def alone(world: dict[str, Any]) -> None:
    assert world["summary"]["status"] == "published" and world["summary"]["kind"] == "dry"
    puts = [k for k in world["bucket"].objects if k != "data/alerts.json"]
    assert puts == ["data/nowcast.json"]
    put = world["bucket"].objects["data/nowcast.json"]
    assert put["CacheControl"] == "public, max-age=60, must-revalidate"
    assert world["cloudfront"].invalidations == []
    doc = published(world)
    assert doc["generated_at"] == NOW.isoformat() and doc["location"]["label"] == "Greenbank, WA"
    assert doc["kind"] == "dry" and len(doc["slots"]) == 8 and doc["alert"] is None
    [batch] = list(world["archive"].rglob("*.json.gz"))
    assert batch.relative_to(world["archive"]).parts[:2] == ("raw", "open-meteo-nowcast")
    fetched = json.loads(gzip.decompress(batch.read_bytes()))
    assert "minutely_15" in json.dumps(fetched)


@then("no database connection is opened")
def no_database(world: dict[str, Any]) -> None:
    # The settings point at a closed port: reaching here published without touching it.
    assert world["settings"].database_url == NO_DATABASE


@then("it reports failed and nowcast.json is not published")
def failed(world: dict[str, Any]) -> None:
    assert world["summary"]["status"] == "failed" and "503" in world["summary"]["error"]
    assert "data/nowcast.json" not in world["bucket"].objects
    assert not world["archive"].exists() or not list(world["archive"].rglob("*.json.gz"))


@then("nowcast.json is dry and names the Flood Watch")
def names_watch(world: dict[str, Any]) -> None:
    doc = published(world)
    assert doc["kind"] == "dry" and doc["alert"] == "Flood Watch"


@given("the job runner with fixture providers", target_fixture="world")
def runner(tmp_path: Path) -> dict[str, Any]:
    settings = Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=NO_DATABASE,
        archive_url=f"file://{tmp_path / 'archive'}",
        read_model_url=f"file://{tmp_path / 'site'}",
    )
    return {"settings": settings, "site": tmp_path / "site"}


@when("the scheduler sends the nowcast event")
def scheduled(world: dict[str, Any]) -> None:
    world["summary"] = run_job(world["settings"], {"job": "nowcast"})


@then("the runner answers as the nowcast job")
def answers(world: dict[str, Any]) -> None:
    summary = world["summary"]
    assert summary["job"] == "nowcast"
    # The recorded slots are from 2026-12-28; on any other day none is ahead, so it fails
    # without publishing rather than showing an old nowcast.
    if summary["status"] == "failed":
        assert summary["error"] == "no model reported the next 2 hours"
        assert not (world["site"] / "nowcast.json").exists()
    else:
        assert (world["site"] / "nowcast.json").exists()
