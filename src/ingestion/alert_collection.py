"""Alert collection (TASK-0013): one multi-zone fetch, stored by CAP id."""

from __future__ import annotations

import asyncio

import httpx

from core.location import GREENBANK_NWS
from forecasts.alert_store import AlertStore
from forecasts.alerts import AlertRecord
from ingestion.archive import PayloadArchive, archiving
from ingestion.outcomes import SourceOutcome
from observations.store import ObservationStore
from providers.models import Alert
from providers.nws import NwsAdapter
from providers.retry import classify, describe, status_of

NWS_ALERTS = "nws-alerts"
FETCH_TIMEOUT_S = 15.0


def to_alert_record(alert: Alert) -> AlertRecord:
    return AlertRecord(
        id=alert.id,
        event=alert.event,
        status=alert.status,
        message_type=alert.message_type,
        severity=alert.severity,
        urgency=alert.urgency,
        certainty=alert.certainty,
        headline=alert.headline,
        description=alert.description,
        instruction=alert.instruction,
        area=alert.area,
        zones=alert.zones,
        references=alert.references,
        sent=alert.sent,
        effective=alert.effective,
        onset=alert.onset,
        expires=alert.expires,
        ends=alert.ends,
    )


async def fetch_alerts(nws: NwsAdapter, archive: PayloadArchive | None) -> list[AlertRecord]:
    """Every alert for Greenbank's zones; archived under ``raw/nws-alerts/`` when given one."""
    async with asyncio.timeout(FETCH_TIMEOUT_S):
        if archive is None:
            fetched = await nws.active_alerts(GREENBANK_NWS.alert_zones)
        else:
            async with archiving(nws, archive, NWS_ALERTS):
                fetched = await nws.active_alerts(GREENBANK_NWS.alert_zones)
    return [to_alert_record(a) for a in fetched if a.id]


async def collect_alerts(
    db: ObservationStore, store: AlertStore, nws: NwsAdapter, archive: PayloadArchive
) -> SourceOutcome:
    started = db.clock()
    try:
        records = await fetch_alerts(nws, archive)
    except (httpx.HTTPError, TimeoutError, ValueError, KeyError) as error:
        reason = describe(error)
        await db.record_failed_run(NWS_ALERTS, reason, classify(error), status_of(error))
        return SourceOutcome(NWS_ALERTS, "failed", error=reason)
    now = db.clock()
    before = {a.id for a in await store.active(now)}
    inserted = await store.record(records, now)
    after = {a.id for a in await store.active(now)}
    # An alert leaving the active set writes no row but must still republish alerts.json,
    # so each one counts as updated.
    updated = len(before - after)
    await db.record_succeeded_run(NWS_ALERTS, started, inserted)
    return SourceOutcome(NWS_ALERTS, "ok", inserted=inserted, updated=updated)
