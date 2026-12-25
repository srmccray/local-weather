"""Seed a week of hourly observations derived from the recorded NWS fixtures (dev only).

Usage: uv run python scripts/seed.py --week [--url URL]
Values follow a gentle diurnal curve around the fixture reading; the ledger records
provider ``seed`` so seeded rows are easy to tell apart.
"""

from __future__ import annotations

import argparse
import asyncio
import math
import sys
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from core.settings import Settings  # noqa: E402
from ingestion.observation_mapping import to_record  # noqa: E402
from observations.aggregate import ObservationRecord  # noqa: E402
from observations.store import IngestResult, ObservationStore  # noqa: E402
from providers.nws import build_nws_adapter  # noqa: E402

STATIONS = ("K0S9", "KNUW")
HOURS = 7 * 24


def diurnal(base: float | None, hour: int, amplitude: float) -> float | None:
    if base is None:
        return None
    return round(base + amplitude * math.sin((hour - 9) / 24 * 2 * math.pi), 2)


async def seed_week(url: str, now: datetime | None = None) -> IngestResult:
    end = (now or datetime.now(UTC)).replace(minute=0, second=0, microsecond=0)
    async with build_nws_adapter(Settings(provider_mode="fixtures", _env_file=None)) as nws:
        latest = [await nws.latest_observation(s) for s in STATIONS]
    records: list[ObservationRecord] = []
    for obs in latest:
        for back in range(HOURS):
            at = end - timedelta(hours=back)
            local_hour = (at.hour - 8) % 24
            shifted = replace(
                obs,
                observed_at=at,
                temperature_c=diurnal(obs.temperature_c, local_hour, 3.0),
                dewpoint_c=diurnal(obs.dewpoint_c, local_hour, 1.0),
            )
            records.append(to_record(shifted, fetched_at=end))
    store = ObservationStore.from_url(url)
    try:
        return await store.record_observations("seed", records)
    finally:
        await store.dispose()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--week", action="store_true", required=True)
    parser.add_argument("--url", help="SQLAlchemy async URL; defaults to DATABASE_URL")
    args = parser.parse_args(argv)
    result = asyncio.run(seed_week(args.url or Settings().database_url))
    print(f"seeded: {result.inserted} inserted, {result.updated} updated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
