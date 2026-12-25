"""US-0033 scenarios: the alerts job through its public entry point and the read-model sink."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from pytest_bdd import given, scenarios, then, when

from core.settings import Settings
from ingestion.alert_poll import PollSummary, PublishedDigest, poll_alerts
from ingestion.archive import archive_from_url
from ingestion.publish import ReadModelSink, sink_from_url
from tests.identity_sandbox import signed_in_client
from tests.test_alerts_bdd import FeedTransport, feature, feed

scenarios("alert_poller.feature")

POLL_AT = datetime(2026, 12, 25, 5, 0, tzinfo=UTC)
UNREACHABLE = "sqlite+aiosqlite:////nonexistent-dir/never/weather.db"


class RecordingS3:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    def put_object(self, **kwargs: Any) -> None:
        self.objects[kwargs["Key"]] = kwargs["Body"]

    def get_object(self, **kwargs: Any) -> dict[str, Any]:
        if kwargs["Key"] not in self.objects:
            error = Exception("missing")
            error.response = {"Error": {"Code": "NoSuchKey"}}  # type: ignore[attr-defined]
            raise error

        class Body:
            def __init__(self, data: bytes) -> None:
                self.data = data

            def read(self) -> bytes:
                return self.data

        return {"Body": Body(self.objects[kwargs["Key"]])}


class RecordingCloudFront:
    def __init__(self) -> None:
        self.paths: list[list[str]] = []

    def create_invalidation(self, **kwargs: Any) -> None:
        self.paths.append(kwargs["InvalidationBatch"]["Paths"]["Items"])


def settings_for(database_url: str, tmp_path: Path) -> Settings:
    return Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=database_url,
        archive_url=f"file://{tmp_path / 'archive'}",
        read_model_url="s3://site-bucket/data",
    )


def poll(
    world: dict[str, Any],
    payload: dict[str, Any],
    when: datetime = POLL_AT,
    database_url: str | None = None,
    published: PublishedDigest | None = None,
) -> PollSummary:
    settings = world["settings"]
    if database_url is not None:
        settings = settings.model_copy(update={"database_url": database_url})
    sink: ReadModelSink | None = sink_from_url(
        "s3://site-bucket/data", "DIST123", s3=world["s3"], cloudfront=world["cloudfront"]
    )
    return asyncio.run(
        poll_alerts(
            settings,
            sink=sink,
            transport=FeedTransport(payload),
            archive=archive_from_url(settings.archive_url),
            clock=lambda: when,
            published=published or world["published"],
        )
    )


def alerts_json(world: dict[str, Any]) -> dict[str, Any]:
    return dict(json.loads(world["s3"].objects["data/alerts.json"]))


def archive_files(tmp_path: Path) -> list[Path]:
    root = tmp_path / "archive"
    return sorted(root.rglob("*.json.gz")) if root.exists() else []


def new_world(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return {
        "settings": settings_for(database_url, tmp_path),
        "s3": RecordingS3(),
        "cloudfront": RecordingCloudFront(),
        "published": PublishedDigest(),
        "tmp": tmp_path,
    }


@given("alerts.json was published from the current feed", target_fixture="world")
def published_current(database_url: str, tmp_path: Path) -> dict[str, Any]:
    world = new_world(database_url, tmp_path)
    world["feed"] = feed(feature("Coastal Flood Watch"), feature("Coastal Flood Advisory"))
    assert poll(world, world["feed"]).status == "published"
    world["before"] = dict(world["s3"].objects)
    world["archived"] = archive_files(tmp_path)
    world["invalidations"] = len(world["cloudfront"].paths)
    return world


@given("a new Coastal Flood Advisory appears in the feed", target_fixture="world")
def new_advisory(database_url: str, tmp_path: Path) -> dict[str, Any]:
    world = new_world(database_url, tmp_path)
    assert poll(world, feed(feature("Coastal Flood Watch"))).status == "published"
    world["cloudfront"].paths.clear()
    world["feed"] = feed(feature("Coastal Flood Watch"), feature("Coastal Flood Advisory"))
    return world


@given("a published advisory has dropped out of the feed", target_fixture="world")
def dropped(database_url: str, tmp_path: Path) -> dict[str, Any]:
    world = new_world(database_url, tmp_path)
    world["advisory"] = feature("Coastal Flood Advisory")
    assert poll(world, feed(world["advisory"])).status == "published"
    world["feed"] = feed()
    return world


@when("the poller runs with a database URL that cannot be reached")
def poll_unreachable(world: dict[str, Any]) -> None:
    world["summary"] = poll(world, world["feed"], POLL_AT + timedelta(minutes=15), UNREACHABLE)


@when("a cold container polls with a database URL that cannot be reached")
def poll_cold(world: dict[str, Any]) -> None:
    world["summary"] = poll(
        world, world["feed"], POLL_AT + timedelta(minutes=15), UNREACHABLE, PublishedDigest()
    )


@when("the poller runs")
def poll_again(world: dict[str, Any]) -> None:
    world["summary"] = poll(world, world["feed"], POLL_AT + timedelta(minutes=15))


@then('it succeeds with "unchanged", and alerts.json and the archive are untouched')
def check_unchanged(world: dict[str, Any]) -> None:
    summary = world["summary"]
    assert summary.status == "unchanged" and summary.diff.empty
    assert world["s3"].objects == world["before"]
    assert archive_files(world["tmp"]) == world["archived"]
    assert len(world["cloudfront"].paths) == world["invalidations"]


@then(
    "the alert is stored, alerts.json is republished with it, "
    "and only /data/alerts.json is invalidated"
)
def check_new(world: dict[str, Any]) -> None:
    advisory_id = feature("Coastal Flood Advisory")["properties"]["id"]
    summary = world["summary"]
    assert summary.status == "published" and summary.diff.added == (advisory_id,)
    assert advisory_id in [a["id"] for a in alerts_json(world)["alerts"]]
    assert world["cloudfront"].paths == [["/data/alerts.json"]]
    at = POLL_AT + timedelta(minutes=15)
    with signed_in_client(world["settings"], clock=lambda: at) as client:
        history = client.get("/api/v1/alerts?active=false").json()
    assert advisory_id in {a["id"] for a in history}


@then("alerts.json lists no alerts and the run summary reports it as removed")
def check_removed(world: dict[str, Any]) -> None:
    summary = world["summary"]
    assert summary.status == "published"
    assert summary.diff.removed == (world["advisory"]["properties"]["id"],)
    assert alerts_json(world)["alerts"] == []
    assert summary.as_dict()["removed"] == [world["advisory"]["properties"]["id"]]
