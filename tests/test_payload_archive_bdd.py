"""US-0032 scenarios: the archiving wrapper and the replay CLI (file archive, SQLite)."""

from __future__ import annotations

import asyncio
import copy
import gzip
import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from importlib.resources import files
from pathlib import Path
from typing import Any

from pytest_bdd import given, scenarios, then, when

from core.settings import Settings
from ingestion.archive import (
    ArchiveBatch,
    ArchivedFetch,
    FileArchive,
    archive_from_url,
    archiving,
    encode,
)
from ingestion.archive_keys import archive_key
from ingestion.observation_mapping import to_record
from observations.migrate import upgrade
from observations.store import ObservationStore
from providers.nws import build_nws_adapter
from providers.nws_normalize import parse_observation

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads(
    (files("providers") / "fixtures" / "nws" / "observation_K0S9.json").read_text()
)

scenarios("payload_archive.feature")


def run(coro: Any) -> Any:
    return asyncio.run(coro)


@given(
    "ARCHIVE_URL pointing at a local directory and the NWS fixture adapter",
    target_fixture="archive_dir",
)
def archive_dir(tmp_path: Path) -> Path:
    return tmp_path / "archive"


async def fetch_archived(archive_dir: Path) -> None:
    archive = archive_from_url(f"file://{archive_dir}")
    adapter = build_nws_adapter(Settings(provider_mode="fixtures", _env_file=None))
    async with adapter, archiving(adapter, archive, "nws") as nws:
        await nws.latest_observation("K0S9")


@when("observations for K0S9 are fetched through the archiving wrapper")
def fetch(archive_dir: Path) -> None:
    run(fetch_archived(archive_dir))


@then(
    "one gzip object exists under today's raw/nws/ prefix and decompresses to the fetched payload"
)
def check_archived(archive_dir: Path) -> None:
    today = datetime.now(UTC)
    objects = list((archive_dir / f"raw/nws/{today:%Y/%m/%d}").glob("*.json.gz"))
    assert len(objects) == 1
    doc = json.loads(gzip.decompress(objects[0].read_bytes()))
    [fetch] = doc["fetches"]
    assert fetch["url"].endswith("/stations/K0S9/observations/latest")
    assert fetch["status"] == 200
    assert fetch["payload"] == FIXTURE


def shifted_payload(at: datetime) -> dict[str, Any]:
    payload = copy.deepcopy(FIXTURE)
    payload["properties"]["timestamp"] = at.isoformat()
    payload["properties"]["temperature"]["value"] = round(5 + (at.hour % 12) / 2, 1)
    return payload


async def build_week(archive: FileArchive, original_url: str, now: datetime) -> int:
    store = ObservationStore.from_url(original_url)
    try:
        for back in range(1, 7 * 24 - 1):
            run_at = now - timedelta(hours=back)
            observed = run_at - timedelta(minutes=20)
            url = "https://api.weather.gov/stations/K0S9/observations/latest"
            payload = shifted_payload(observed)
            batch = ArchiveBatch("nws", run_at, (ArchivedFetch(url, run_at, 200, payload),))
            await archive.put(archive_key("nws", run_at), encode(batch))
            await store.record_observations(
                "nws", [to_record(parse_observation(payload, "K0S9"), run_at)]
            )
        return await store.count()
    finally:
        await store.dispose()


@given("an archive of 7 days of payloads and an empty database", target_fixture="week")
def week(tmp_path: Path) -> dict[str, Any]:
    original = f"sqlite+aiosqlite:///{tmp_path / 'original.db'}"
    rebuilt = f"sqlite+aiosqlite:///{tmp_path / 'rebuilt.db'}"
    upgrade(original)
    upgrade(rebuilt)
    archive_root = tmp_path / "archive"
    count = run(build_week(FileArchive(archive_root), original, datetime.now(UTC)))
    assert count == 7 * 24 - 2
    return {"archive": archive_root, "rebuilt": rebuilt, "original_count": count}


@when("running scripts/replay.py --since 7d", target_fixture="replayed")
def replay(week: dict[str, Any]) -> subprocess.CompletedProcess[str]:
    cmd = [
        sys.executable,
        str(ROOT / "scripts" / "replay.py"),
        "--since",
        "7d",
        "--archive-url",
        f"file://{week['archive']}",
        "--url",
        week["rebuilt"],
    ]
    return subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)


async def count(url: str) -> int:
    store = ObservationStore.from_url(url)
    try:
        return await store.count()
    finally:
        await store.dispose()


@then("observation counts equal those of the original database")
def check_counts(week: dict[str, Any], replayed: subprocess.CompletedProcess[str]) -> None:
    assert replayed.returncode == 0, replayed.stderr
    assert run(count(week["rebuilt"])) == week["original_count"]
    total = week["original_count"]
    assert f"{total} inserted, 0 updated" in replayed.stdout
