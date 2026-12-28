"""Provenance and export for the Data Explorer (TASK-0079, ADR-0028, ADR-0021).

- ``GET /api/v1/records``: the stored observation row for one station and time, its ingestion
  run, and the archived provider payload when the archive holds it.
- ``GET /api/v1/export.csv``: the raw rows of the current view as CSV.

Everything leaving here passes ``composition.redact``. If the home position survives redaction
the route answers ``500`` and logs the field path only.
"""

from __future__ import annotations

import csv
import io
import logging
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from almanac.history_store import HistoryStore
from analytics import series as ser
from composition.redact import LocationLeak, redact
from core.location import HomeLocation
from ingestion.archive import PayloadArchive, decode
from ingestion.archive_keys import day_prefixes, parse_key
from ingestion.collector import ARCHIVE_PROVIDER, OBSERVATIONS
from observations.explore_store import ExploreStore
from observations.tables import observations as observation_table

log = logging.getLogger(__name__)

CACHE = "private, max-age=60"
MAX_ROWS = 50_000
#: How far the archive batch and the ledger run may sit from the row's fetch time.
NEAR = timedelta(minutes=15)
#: Row source prefix -> (ledger provider, archive provider) that ingested it.
ORIGINS = {"nws:": (OBSERVATIONS, ARCHIVE_PROVIDER)}
MEASURED = frozenset(
    c.name for c in observation_table.columns if c.name not in {"qc", "description"}
)


class RunOut(BaseModel):
    id: int
    provider: str
    started_at: datetime
    finished_at: datetime | None
    status: str
    rows_inserted: int
    rows_updated: int


class ArchivedOut(BaseModel):
    key: str
    url: str
    fetched_at: datetime
    #: The provider's own record for this time, redacted.
    payload: Any


class RecordOut(BaseModel):
    source: str
    station: str
    observed_at: datetime
    kind: str
    fetched_at: datetime
    revision: int
    qc: Any
    #: Stored values by column; ``None`` where the provider sent nothing.
    values: dict[str, float | str | None]
    run: RunOut | None
    archived: ArchivedOut | None


def _leak(err: LocationLeak) -> HTTPException:
    log.error("location leak blocked at %s", err.path)
    return HTTPException(500, "The record could not be shown safely.")


def _matching_feature(payload: Any, at: datetime) -> Any:
    """The GeoJSON feature in an NWS observations payload whose timestamp is ``at``."""
    if not isinstance(payload, dict):
        return None
    for feature in payload.get("features") or []:
        stamp = (feature.get("properties") or {}).get("timestamp")
        try:
            if stamp and datetime.fromisoformat(stamp) == at:
                return feature
        except ValueError:
            continue
    return None


async def find_archived(
    archive: PayloadArchive, provider: str, station: str, observed_at: datetime, fetched: datetime
) -> ArchivedOut | None:
    """The archived fetch for ``station`` from the batch that started just before ``fetched``."""
    keys: list[tuple[datetime, str]] = []
    for prefix in day_prefixes(provider, fetched - NEAR, fetched):
        for key in await archive.list(prefix):
            try:
                _, started = parse_key(key)
            except ValueError:
                continue
            if fetched - NEAR <= started <= fetched:
                keys.append((started, key))
    for _, key in sorted(keys, reverse=True):
        batch = decode(await archive.get(key))
        for fetch in batch.fetches:
            if f"/stations/{station}/observations" not in fetch.url:
                continue
            feature = _matching_feature(fetch.payload, observed_at)
            if feature is not None:
                return ArchivedOut(
                    key=key, url=fetch.url, fetched_at=fetch.fetched_at, payload=feature
                )
    return None


def _csv_lines(rows: list[dict[str, Any]]) -> Iterator[str]:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["time", "station", "variable", "value", "unit"])
    for row in rows:
        writer.writerow([row["time"], row["station"], row["variable"], row["value"], row["unit"]])
        yield buffer.getvalue()
        buffer.seek(0)
        buffer.truncate()
    yield buffer.getvalue()


def build_raw_router(
    observations: ExploreStore,
    history: HistoryStore,
    archive: PayloadArchive,
    home: HomeLocation,
) -> APIRouter:
    router = APIRouter(tags=["explorer"])

    @router.get("/records", response_model=RecordOut)
    async def get_record(response: Response, station: str, at: datetime) -> RecordOut:
        """The stored row for ``station`` at ``at`` with its fetch time, revision, QC, the run
        that ingested it and, when archived, the provider's payload for it (redacted)."""
        at = at if at.tzinfo else at.replace(tzinfo=UTC)
        row = await observations.record(station, at)
        if row is None:
            raise HTTPException(404, "No stored observation for that station and time.")
        origin = next((o for p, o in ORIGINS.items() if row["source"].startswith(p)), None)
        run = archived = None
        if origin is not None:
            ledger, provider = origin
            run = await observations.run_near(ledger, row["fetched_at"], NEAR)
            try:
                archived = await find_archived(archive, provider, station, at, row["fetched_at"])
            except Exception as err:  # provenance is best effort; S3 errors vary
                log.warning("archive unavailable for a record: %s", type(err).__name__)
        values = {k: v for k, v in row.items() if k in MEASURED and k not in RecordOut.model_fields}
        doc = RecordOut(
            source=row["source"],
            station=row["station"],
            observed_at=row["observed_at"],
            kind=row["kind"],
            fetched_at=row["fetched_at"],
            revision=row["revision"],
            qc=row["qc"],
            values=values,
            run=None if run is None else RunOut(**run.__dict__),
            archived=archived,
        ).model_dump(mode="json")
        try:
            safe = redact(doc, home, measured=MEASURED)
        except LocationLeak as err:
            raise _leak(err) from None
        response.headers["Cache-Control"] = CACHE
        return RecordOut.model_validate(safe)

    @router.get("/export.csv", response_class=StreamingResponse)
    async def get_export(
        variable: str,
        station: Annotated[list[str], Query(min_length=1, max_length=ser.MAX_STATIONS)],
        start: Annotated[datetime, Query(alias="from")],
        end: Annotated[datetime, Query(alias="to")],
    ) -> StreamingResponse:
        """The raw rows of one variable for up to 4 stations over ``[from, to]`` as CSV, at
        most 50,000 rows (observations span at most 400 days)."""
        start = start if start.tzinfo else start.replace(tzinfo=UTC)
        end = end if end.tzinfo else end.replace(tzinfo=UTC)
        reason = ser.check_range(variable, start, end, 1)
        if reason is not None:
            raise HTTPException(422, reason)
        column, unit = ser.column(variable), ser.VARIABLES[variable]
        rows: list[dict[str, Any]] = []
        for name in dict.fromkeys(station):
            if ser.is_daily(variable):
                days = await history.daily_series(name, column, start.date(), end.date())
                found: list[tuple[datetime | date, Any]] = list(days)
            else:
                found = list(await observations.series_rows(name, column, start, end))
            rows.extend(
                {
                    "time": t.isoformat(),
                    "station": name,
                    "variable": variable,
                    "value": v,
                    "unit": unit,
                }
                for t, v in found
            )
            if len(rows) > MAX_ROWS:
                raise HTTPException(422, f"More than {MAX_ROWS:,} rows: narrow the range.")
        try:
            safe = redact(rows, home, measured={"value"})
        except LocationLeak as err:
            raise _leak(err) from None
        filename = f"{variable}-{start:%Y%m%d}-{end:%Y%m%d}.csv".replace("daily.", "daily-")
        return StreamingResponse(
            _csv_lines(safe),
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Cache-Control": CACHE,
            },
        )

    return router
