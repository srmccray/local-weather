"""The 15-minute alert poller (TASK-0033): database work only when the active set changes.

NWS ignores ``If-None-Match`` on ``/alerts/active`` (it always answers 200), so change
detection is local: the digest of the fetched active set is compared with the
published ``alerts.json``. An unchanged poll opens no database connection, writes no
archive object and publishes nothing. The hourly collector keeps recording the feed,
so alert freshness stays truthful between changes.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from typing import Any

import httpx

from core.settings import Settings
from forecasts.alert_diff import AlertDiff, changed, diff
from forecasts.alert_store import AlertStore
from forecasts.alerts import active, digest
from forecasts.store import ForecastStore
from ingestion.alert_collection import NWS_ALERTS, fetch_alerts
from ingestion.archive import ArchiveRecorder, PayloadArchive, archive_from_url
from ingestion.freshness import source_freshness
from ingestion.publish import ReadModelSink, sink_from_url
from ingestion.read_models import alerts_document
from ingestion.scheduler_policy import sources_for
from observations.store import ObservationStore
from providers.nws import build_nws_adapter
from providers.retry import describe

ALERTS_FILE = "alerts.json"


@dataclass
class PublishedDigest:
    """The last published ``(digest, ids)`` per sink, kept across warm invocations."""

    by_sink: dict[str, tuple[str, tuple[str, ...]]] = field(default_factory=dict)

    async def get(self, key: str, sink: ReadModelSink) -> tuple[str | None, tuple[str, ...]]:
        if key in self.by_sink:
            return self.by_sink[key]
        body = await sink.read(ALERTS_FILE)
        if body is None:
            return None, ()
        doc = json.loads(body)
        return doc.get("digest"), tuple(a["id"] for a in doc.get("alerts", ()))


#: Module state survives between invocations of a warm Lambda container.
PUBLISHED = PublishedDigest()


@dataclass(frozen=True)
class PollSummary:
    started_at: datetime
    status: str  # "unchanged", "published" or "failed"
    diff: AlertDiff = AlertDiff((), ())
    error: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "job": "alerts",
            "status": self.status,
            "started_at": self.started_at.isoformat(),
            "added": list(self.diff.added),
            "removed": list(self.diff.removed),
            **({"error": self.error} if self.error else {}),
        }


async def poll_alerts(
    settings: Settings,
    *,
    sink: ReadModelSink | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
    archive: PayloadArchive | None = None,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    published: PublishedDigest = PUBLISHED,
) -> PollSummary:
    now = clock()
    target = sink or sink_from_url(settings.read_model_url, settings.distribution_id)
    if target is None:
        return PollSummary(now, "failed", error="READ_MODEL_URL is not set")
    recorder = ArchiveRecorder(clock)
    try:
        async with build_nws_adapter(settings, transport) as nws:
            hooks = nws.client.event_hooks
            hooks["response"] = [*hooks.get("response", []), recorder.on_response]
            records = await fetch_alerts(nws, None)
    except (httpx.HTTPError, TimeoutError, ValueError, KeyError) as error:
        return PollSummary(now, "failed", error=describe(error))
    fetched = [replace(r, last_seen_at=now) for r in records]
    current = active(fetched, now, now)
    current_digest = digest(current)
    key = settings.read_model_url or repr(target)
    old_digest, old_ids = await published.get(key, target)
    change = diff(old_ids, [a.id for a in current])
    if not changed(old_digest, current_digest):
        return PollSummary(now, "unchanged")
    db = ObservationStore.from_url(settings.database_url, clock=clock)
    try:
        store = AlertStore(db.engine)
        inserted = await store.record(records, now)
        await db.record_succeeded_run(NWS_ALERTS, now, inserted)
        stored = await store.active(now)
        sources = await source_freshness(db, ForecastStore(db.engine), now, sources_for(settings))
    finally:
        await db.dispose()
    await recorder.flush(archive or archive_from_url(settings.archive_url), NWS_ALERTS, now)
    await target.publish({ALERTS_FILE: alerts_document(stored, now, sources)})
    published.by_sink[key] = (digest(stored), tuple(a.id for a in stored))
    return PollSummary(now, "published", change)
