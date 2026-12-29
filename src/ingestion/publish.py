"""Publish read models (TASK-0031) behind a ``ReadModelSink`` port.

``S3Sink`` writes ``data/<name>`` to the site bucket and invalidates ``/data/*`` once
per publish: the first 1,000 invalidation paths a month are free, and a wildcard counts
as one. ``FileSink`` writes a local directory for ``dev.py up``.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Mapping
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any, Protocol
from zoneinfo import ZoneInfo

from almanac.climate_query import climate_today, water_year_today
from almanac.garden import (
    chill_hours,
    garden_doc,
    hourly_means,
    season_gdd,
    season_start,
    soil_doc,
)
from almanac.history_coverage import coverage, era5_through
from almanac.history_days import days_doc
from almanac.history_store import HistoryStore
from almanac.hourly_store import HourlyStore
from almanac.kp_store import KpStore
from almanac.rollups import local_day
from almanac.tide_store import TideStore
from forecasts.alert_store import AlertStore
from forecasts.marine_store import MarineStore
from forecasts.period_store import PeriodStore
from forecasts.store import ForecastStore
from ingestion.backfill import COUPEVILLE_SID
from ingestion.forecast_docs import forecast_inputs
from ingestion.freshness import source_freshness
from ingestion.read_models import HISTORY_DAYS, TIDE_DAYS, ReadModelInputs, render
from ingestion.scheduler_policy import SOURCES, Source
from observations.air_store import AirStore
from observations.explore_store import ExploreStore
from observations.store import ObservationStore

CACHE_CONTROL = "public, max-age=60, must-revalidate"
HISTORY_ROWS = 2000


class ReadModelSink(Protocol):
    async def publish(self, files: Mapping[str, bytes], *, invalidate: bool = True) -> None: ...

    async def read(self, name: str) -> bytes | None:
        """The published file, or ``None`` when it has not been published yet."""
        ...


class FileSink:
    def __init__(self, root: Path) -> None:
        self.root = root

    async def publish(self, files: Mapping[str, bytes], *, invalidate: bool = True) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        for name, body in files.items():
            temp = self.root / f".{name}.tmp"
            temp.write_bytes(body)
            temp.replace(self.root / name)

    async def read(self, name: str) -> bytes | None:
        path = self.root / name
        return path.read_bytes() if path.is_file() else None


class S3Sink:
    def __init__(
        self, s3: Any, bucket: str, prefix: str, cloudfront: Any, distribution_id: str
    ) -> None:
        self.s3, self.bucket, self.prefix = s3, bucket, prefix.strip("/")
        self.cloudfront, self.distribution_id = cloudfront, distribution_id
        self.invalidation_path = f"/{self.prefix}/*" if self.prefix else "/*"

    async def publish(self, files: Mapping[str, bytes], *, invalidate: bool = True) -> None:
        for name, body in files.items():
            await asyncio.to_thread(
                self.s3.put_object,
                Bucket=self.bucket,
                Key=self.key(name),
                Body=body,
                ContentType="application/json",
                CacheControl=CACHE_CONTROL,
            )
        # The nowcast skips invalidation: read models carry max-age=60 (ADR-0030 §6).
        if self.distribution_id and invalidate:
            # One file (the alert poller) invalidates only itself; a full publish uses /data/*.
            single = len(files) == 1
            paths = [self.file_path(next(iter(files)))] if single else [self.invalidation_path]
            await asyncio.to_thread(
                self.cloudfront.create_invalidation,
                DistributionId=self.distribution_id,
                InvalidationBatch={
                    "Paths": {
                        "Quantity": len(paths),
                        "Items": paths,
                    },
                    "CallerReference": f"read-models-{uuid.uuid4()}",
                },
            )

    def key(self, name: str) -> str:
        return f"{self.prefix}/{name}" if self.prefix else name

    def file_path(self, name: str) -> str:
        return f"/{self.key(name)}"

    async def read(self, name: str) -> bytes | None:
        try:
            response = await asyncio.to_thread(
                self.s3.get_object, Bucket=self.bucket, Key=self.key(name)
            )
        except Exception as error:  # botocore ClientError; boto3 is imported lazily
            code = getattr(error, "response", {}).get("Error", {}).get("Code")
            if code in {"NoSuchKey", "404"}:
                return None
            raise
        return bytes(response["Body"].read())


def sink_from_url(
    url: str, distribution_id: str = "", s3: Any = None, cloudfront: Any = None
) -> ReadModelSink | None:
    """``None`` when ``READ_MODEL_URL`` is unset: nothing is published."""
    if not url:
        return None
    if url.startswith("file://"):
        return FileSink(Path(url.removeprefix("file://")))
    if url.startswith("s3://"):
        bucket, _, prefix = url.removeprefix("s3://").partition("/")
        if not bucket:
            raise ValueError("READ_MODEL_URL needs a bucket: s3://<bucket>/<prefix>")
        if s3 is None or cloudfront is None:
            import boto3

            s3 = s3 or boto3.client("s3")
            cloudfront = cloudfront or boto3.client("cloudfront")
        return S3Sink(s3, bucket, prefix, cloudfront, distribution_id)
    raise ValueError(f"READ_MODEL_URL must be file:// or s3://, got {url!r}")


#: The station whose hourly means stand in for ERA5 during its lag: the 5-minute CWOP site.
CHILL_STATION = "C1035"
#: Kp periods that can overlap the night in progress or the coming one (TASK-0124).
KP_BEFORE = timedelta(hours=18)
KP_AHEAD = timedelta(hours=36)


async def garden_inputs(
    db: ObservationStore, days: list[dict[str, Any]], today: date, zone: ZoneInfo, now: datetime
) -> dict[str, Any]:
    """``garden.json``: degree days from the merged history, chill hours from ERA5 hourly plus
    the station's hourly means past ERA5's lag (TASK-0082)."""
    start = datetime.combine(season_start(today), time(), tzinfo=zone)
    modelled = await HourlyStore(db.engine).since("era5", start)
    after = max((t for t, _ in modelled), default=start)
    rows = await ExploreStore(db.engine).series_rows(CHILL_STATION, "temperature_c", after, now)
    chill = chill_hours(modelled, hourly_means(rows), today, zone, now)
    forecast = await ForecastStore(db.engine).latest("open-meteo", "best_match")
    soil_hours = [(h.valid_at, h.soil_temp_6cm_c) for h in forecast.hours] if forecast else []
    soil = soil_doc(soil_hours, now, zone) if soil_hours else None
    return garden_doc(season_gdd(days, today), chill, soil)


async def gather_inputs(
    db: ObservationStore,
    stations: tuple[str, ...],
    now: datetime,
    sources: tuple[Source, ...] = SOURCES,
    zone: ZoneInfo | None = None,
) -> ReadModelInputs:
    since = now - timedelta(hours=24)
    past = HistoryStore(db.engine)
    today = local_day(now, zone or ZoneInfo("UTC"))
    first = today - timedelta(days=HISTORY_DAYS - 1)
    records = await past.between(first, today)
    days = days_doc(first, today, records, await past.normals(COUPEVILLE_SID))
    forecasts = ForecastStore(db.engine)
    marine = MarineStore(db.engine)
    history = {s: await db.observations_since(s, since, HISTORY_ROWS) for s in stations}
    garden = await garden_inputs(db, days, today, zone or ZoneInfo("UTC"), now)
    forecast = await forecast_inputs(forecasts, now)
    return ReadModelInputs(
        history=history,
        vintage=forecast.vintage,
        nws=forecast.nws,
        selection=forecast.selection,
        sources=await source_freshness(db, forecasts, now, sources),
        alerts=await AlertStore(db.engine).active(now),
        tides=await TideStore(db.engine).snapshot(now, TIDE_DAYS),
        air=await AirStore(db.engine).summary(now),
        periods=await PeriodStore(db.engine).latest(),
        marine_zones=await marine.zones(),
        marine_hours=await marine.hours(now - timedelta(hours=1)),
        history_days=days,
        history_coverage=coverage(days, today, era5_through(records)),
        climate={
            **await climate_today(past, today),
            "month": [d for d in days if d["date"].replace(day=1) == today.replace(day=1)],
            "water_year": await water_year_today(past, today, days),
        },
        garden=garden,
        kp=[
            (k.start, k.kp)
            for k in await KpStore(db.engine).between(now - KP_BEFORE, now + KP_AHEAD)
        ],
    )


async def publish_read_models(
    db: ObservationStore,
    sink: ReadModelSink,
    stations: tuple[str, ...],
    now: datetime,
    zone: ZoneInfo,
    sources: tuple[Source, ...] = SOURCES,
) -> tuple[tuple[str, ...], int]:
    """The documents written, and how many history days are overdue (TASK-0051)."""
    inputs = await gather_inputs(db, stations, now, sources, zone)
    files = render(inputs, now, zone)
    await sink.publish(files)
    return tuple(sorted(files)), len(inputs.history_coverage.get("overdue", ()))
