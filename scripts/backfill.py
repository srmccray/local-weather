"""Load the long daily history (TASK-0016); safe to rerun, resumes where it stopped.

Usage: uv run python scripts/backfill.py
           [--source era5|era5-hourly|acis-coupeville|cocorahs-greenbank]
                                          [--until YYYY-MM-DD] [--url DATABASE_URL]
                                          [--archive-url URL] [--pace SECONDS]

Without --until it loads everything to the present and runs until done (no time box).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import UTC, date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from almanac.history_store import HistoryStore  # noqa: E402
from core.settings import Settings  # noqa: E402
from ingestion.archive import archive_from_url  # noqa: E402
from ingestion.backfill import BackfillSummary, backfill  # noqa: E402
from observations.store import ObservationStore  # noqa: E402


async def run(args: argparse.Namespace) -> BackfillSummary:
    settings = Settings()
    store = ObservationStore.from_url(args.url or settings.database_url)
    try:
        return await backfill(
            settings,
            HistoryStore(store.engine),
            archive_from_url(args.archive_url or settings.archive_url),
            datetime.now(UTC).date(),
            until=args.until,
            only=args.source,
            pace_s=args.pace,
        )
    finally:
        await store.dispose()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--source", choices=("era5", "era5-hourly", "acis-coupeville", "cocorahs-greenbank")
    )
    parser.add_argument("--until", type=date.fromisoformat)
    parser.add_argument("--url", help="database URL (defaults to DATABASE_URL)")
    parser.add_argument("--archive-url", help="raw archive (defaults to ARCHIVE_URL)")
    parser.add_argument(
        "--pace",
        type=float,
        default=6.0,
        help="seconds between hourly ERA5 requests (Open-Meteo rate limits; default 6)",
    )
    summary = asyncio.run(run(parser.parse_args(argv)))
    print(json.dumps(summary.as_dict(), indent=2))
    return 0 if summary.status != "failed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
