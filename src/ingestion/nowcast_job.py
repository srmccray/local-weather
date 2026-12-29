"""The 15-minute nowcast job (TASK-0088, ADR-0030 §6): no database, no invalidation.

One Open-Meteo request at the town point, archived raw (ADR-0018). The active alerts come
from the published ``alerts.json``, so a dry nowcast can defer to a flood or winter alert.
``nowcast.json`` is published alone. Read models carry ``max-age=60``, so it is not
invalidated; one invalidation every 15 minutes would pass CloudFront's free 1,000 paths.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import httpx

from core.settings import Settings
from forecasts.nowcast import nowcast, nowcast_doc, slots
from ingestion.archive import ArchiveRecorder, PayloadArchive, archive_from_url
from ingestion.publish import ReadModelSink, sink_from_url
from ingestion.read_models import encode, envelope
from providers.open_meteo import build_open_meteo_adapter
from providers.retry import describe

PROVIDER = "open-meteo-nowcast"
NOWCAST_FILE = "nowcast.json"
ALERTS_FILE = "alerts.json"


@dataclass(frozen=True)
class NowcastSummary:
    started_at: datetime
    status: str  # "published" or "failed"
    kind: str | None = None
    error: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "job": "nowcast",
            "status": self.status,
            "started_at": self.started_at.isoformat(),
            "kind": self.kind,
            **({"error": self.error} if self.error else {}),
        }


def _still_active(doc: dict[str, Any], now: datetime) -> bool:
    end = doc.get("ends") or doc.get("expires")
    return end is None or datetime.fromisoformat(end) > now


async def published_alerts(sink: ReadModelSink, now: datetime) -> Sequence[tuple[str, list[str]]]:
    """``(event, zones)`` of the alerts in ``alerts.json`` that have not ended by ``now``."""
    body = await sink.read(ALERTS_FILE)
    if body is None:
        return ()
    docs = json.loads(body).get("alerts", ())
    return [(d["event"], list(d.get("zones", ()))) for d in docs if _still_active(d, now)]


async def run_nowcast(
    settings: Settings,
    *,
    sink: ReadModelSink | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
    archive: PayloadArchive | None = None,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> NowcastSummary:
    now = clock()
    target = sink or sink_from_url(settings.read_model_url, settings.distribution_id)
    if target is None:
        return NowcastSummary(now, "failed", error="READ_MODEL_URL is not set")
    recorder = ArchiveRecorder(clock)
    try:
        async with build_open_meteo_adapter(settings, transport) as adapter:
            hooks = adapter.client.event_hooks
            hooks["response"] = [*hooks.get("response", []), recorder.on_response]
            payload = await adapter.nowcast()
    except (httpx.HTTPError, TimeoutError, ValueError) as error:
        return NowcastSummary(now, "failed", error=describe(error))
    await recorder.flush(archive or archive_from_url(settings.archive_url), PROVIDER, now)
    cast = nowcast(slots(payload, now), await published_alerts(target, now))
    if cast is None:
        return NowcastSummary(now, "failed", error="no model reported the next 2 hours")
    doc = {**envelope(now, ()), **nowcast_doc(cast)}
    await target.publish({NOWCAST_FILE: encode(doc)}, invalidate=False)
    return NowcastSummary(now, "published", cast.kind)
