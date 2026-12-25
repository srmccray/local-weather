"""Rebuild observations from the raw payload archive.

Usage: uv run python scripts/replay.py --since 7d [--archive-url URL] [--url DATABASE_URL]
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from core.settings import Settings  # noqa: E402
from ingestion.archive import archive_from_url  # noqa: E402
from ingestion.archive_keys import parse_since  # noqa: E402
from ingestion.replay import ReplayResult, replay_observations  # noqa: E402
from observations.store import ObservationStore  # noqa: E402


async def run(archive_url: str, database_url: str, since: datetime) -> ReplayResult:
    store = ObservationStore.from_url(database_url)
    try:
        return await replay_observations(
            archive_from_url(archive_url), store, since, datetime.now(UTC)
        )
    finally:
        await store.dispose()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--since", required=True, help="7d, 36h or an ISO-8601 instant")
    parser.add_argument("--archive-url", help="file://... or s3://...; defaults to ARCHIVE_URL")
    parser.add_argument("--url", help="SQLAlchemy async URL; defaults to DATABASE_URL")
    args = parser.parse_args(argv)
    settings = Settings()
    since = parse_since(args.since, datetime.now(UTC))
    result = asyncio.run(
        run(args.archive_url or settings.archive_url, args.url or settings.database_url, since)
    )
    print(
        f"replayed {result.objects} objects, {result.records} records: "
        f"{result.inserted} inserted, {result.updated} updated"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
