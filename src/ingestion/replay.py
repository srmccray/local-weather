"""Rebuild the observation store from the raw archive (ADR-0023).

Observations only for now; forecast vintages and alerts join when TASK-0012/TASK-0013 land.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlsplit

from ingestion.archive import ArchiveBatch, PayloadArchive, decode
from ingestion.archive_keys import day_prefixes, parse_key
from ingestion.observation_mapping import to_record
from observations.aggregate import ObservationRecord
from observations.store import ObservationStore
from providers.nws_normalize import parse_observation

LATEST_OBSERVATION = re.compile(r"/stations/([A-Z0-9]+)/observations/latest$")


@dataclass(frozen=True)
class ReplayResult:
    objects: int
    records: int
    inserted: int
    updated: int


def observation_records(batch: ArchiveBatch) -> list[ObservationRecord]:
    records = []
    for fetch in batch.fetches:
        match = LATEST_OBSERVATION.search(urlsplit(fetch.url).path)
        if match and fetch.status == 200:
            records.append(to_record(parse_observation(fetch.payload, match[1]), fetch.fetched_at))
    return records


async def replay_observations(
    archive: PayloadArchive,
    store: ObservationStore,
    since: datetime,
    until: datetime,
    provider: str = "nws",
) -> ReplayResult:
    keys = [
        key
        for prefix in day_prefixes(provider, since, until)
        for key in await archive.list(prefix)
        if since <= parse_key(key)[1] <= until
    ]
    records = [r for key in keys for r in observation_records(decode(await archive.get(key)))]
    result = await store.record_observations("replay", records)
    return ReplayResult(len(keys), len(records), result.inserted, result.updated)
