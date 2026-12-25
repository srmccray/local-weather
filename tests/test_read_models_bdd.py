"""US-0031 scenarios: read models published by collect() through the S3 and file sinks."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from pytest_bdd import given, scenarios, then, when

from core.settings import Settings
from ingestion.archive import archive_from_url
from ingestion.collector import CollectSummary, collect
from ingestion.publish import CACHE_CONTROL, ReadModelSink, sink_from_url
from ingestion.read_models import NAMES
from observations.store import ObservationStore

scenarios("read_models.feature")

RUN_AT = datetime(2026, 12, 25, 5, 0, tzinfo=UTC)
#: Clearly fake precise coordinates: they must never reach a read model.
PRECISE = {"home_lat": 48.012345, "home_lon": -122.543210}


class RecordingS3:
    """Stands in for the boto3 S3 client at the sink port (ADR-0020): it records puts."""

    def __init__(self) -> None:
        self.objects: dict[str, dict[str, Any]] = {}

    def put_object(self, **kwargs: Any) -> None:
        self.objects[f"{kwargs['Bucket']}/{kwargs['Key']}"] = kwargs


class RecordingCloudFront:
    def __init__(self) -> None:
        self.invalidations: list[dict[str, Any]] = []

    def create_invalidation(self, **kwargs: Any) -> None:
        self.invalidations.append(kwargs)


def new_world(database_url: str, tmp_path: Path, **overrides: Any) -> dict[str, Any]:
    settings = Settings(
        _env_file=None,
        environment="test",
        provider_mode="fixtures",
        database_url=database_url,
        archive_url=f"file://{tmp_path / 'archive'}",
        **overrides,
    )
    s3, cloudfront = RecordingS3(), RecordingCloudFront()
    sink = sink_from_url("s3://site-bucket/data", "DIST123", s3=s3, cloudfront=cloudfront)
    return {"settings": settings, "s3": s3, "cloudfront": cloudfront, "sink": sink}


def run(world: dict[str, Any], when: datetime, sink: ReadModelSink | None = None) -> CollectSummary:
    settings: Settings = world["settings"]

    async def go() -> CollectSummary:
        store = ObservationStore.from_url(settings.database_url, clock=lambda: when)
        try:
            return await collect(
                settings,
                store=store,
                archive=archive_from_url(settings.archive_url),
                clock=lambda: when,
                read_models=sink or world["sink"],
            )
        finally:
            await store.dispose()

    summary = asyncio.run(go())
    world.setdefault("runs", []).append(summary)
    return summary


def document(world: dict[str, Any], name: str) -> dict[str, Any]:
    return dict(json.loads(world["s3"].objects[f"site-bucket/data/{name}"]["Body"]))


@given(
    "a collector run that records a new K0S9 observation and an NWS vintage",
    target_fixture="world",
)
def fresh_run(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return new_world(database_url, tmp_path)


@given("precise home coordinates are configured", target_fixture="world")
def precise(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return new_world(database_url, tmp_path, **PRECISE)


@given("every source is skipped or unchanged", target_fixture="world")
def already_collected(database_url: str, tmp_path: Path) -> dict[str, Any]:
    world = new_world(database_url, tmp_path)
    run(world, RUN_AT)
    world["s3"].objects.clear()
    world["cloudfront"].invalidations.clear()
    world["files"] = tmp_path / "site" / "data"
    return world


@when("the run finishes")
@when("read models are rendered")
def finish(world: dict[str, Any]) -> None:
    summary = run(world, RUN_AT)
    assert summary.published == (
        "alerts.json",
        "daily.json",
        "hourly.json",
        "now.json",
        "tides.json",
    )


@when("the collector runs")
def run_again(world: dict[str, Any]) -> None:
    run(world, RUN_AT + timedelta(minutes=5))
    run(world, RUN_AT + timedelta(minutes=6), sink_from_url(f"file://{world['files']}"))


@then(
    "now.json has that observation as primary, generated_at is the run time, "
    "hourly.json holds 48 forecast hours, and one /data/* invalidation was requested"
)
def check_fresh(world: dict[str, Any]) -> None:
    now = document(world, "now.json")
    k0s9 = now["stations"]["K0S9"]
    assert k0s9["station"] == "K0S9" and k0s9["source"].startswith("nws:")
    # Primary: the freshest airport under 90 minutes old (KPAE reports last in the fixtures).
    observed = {s: datetime.fromisoformat(o["observed_at"]) for s, o in now["stations"].items()}
    airports = [s for s in ("K0S9", "KNUW", "KPAE") if RUN_AT - observed[s] < timedelta(minutes=90)]
    assert "K0S9" in airports and now["primary"] == max(airports, key=observed.__getitem__)
    assert datetime.fromisoformat(now["generated_at"]) == RUN_AT and now["schema"] == 1
    assert {e["source"] for e in now["sources"]} >= {"nws-observations", "nws-forecast"}
    hourly = document(world, "hourly.json")
    assert len(hourly["hours"]) == 48 and hourly["forecast"]["source"] == "nws"
    assert hourly["station"] == now["primary"] and hourly["observations"]
    assert all(o["station"] == now["primary"] for o in hourly["observations"])
    daily = document(world, "daily.json")
    assert 1 <= len(daily["days"]) <= 7
    for put in world["s3"].objects.values():
        assert put["ContentType"] == "application/json"
        assert put["CacheControl"] == CACHE_CONTROL
    [invalidation] = world["cloudfront"].invalidations
    assert invalidation["DistributionId"] == "DIST123"
    assert invalidation["InvalidationBatch"]["Paths"] == {"Quantity": 1, "Items": ["/data/*"]}


@then("every document's location is 48.09, -122.58 and no precise coordinate appears in any file")
def check_location(world: dict[str, Any]) -> None:
    assert len(world["s3"].objects) == len(NAMES)
    for put in world["s3"].objects.values():
        body = put["Body"].decode()
        location = json.loads(body)["location"]
        assert (location["latitude"], location["longitude"]) == (48.09, -122.58)
        assert "48.0123" not in body and "122.5432" not in body


@then("no file is written and no invalidation is requested")
def check_nothing(world: dict[str, Any]) -> None:
    assert [s.rows_written for s in world["runs"][1:]] == [0, 0]
    assert [s.published for s in world["runs"][1:]] == [(), ()]
    assert world["s3"].objects == {} and world["cloudfront"].invalidations == []
    assert not world["files"].exists()
