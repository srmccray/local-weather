"""FastAPI composition root (ADR-0013, ADR-0014)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import Depends, FastAPI, Query
from pydantic import BaseModel

from core.location import public_projection
from core.settings import Settings, get_settings
from observations.aggregate import VALUE_FIELDS, StoredObservation
from observations.store import ObservationStore

DEFAULT_WINDOW = timedelta(hours=24)


class Location(BaseModel):
    """Coarse public location: 2-decimal coordinates and the town label (ADR-0021)."""

    label: str
    latitude: float
    longitude: float


class Health(BaseModel):
    status: str
    version: str
    environment: str
    provider_mode: str
    database: str


class ObservationOut(BaseModel):
    """One observation in SI units and UTC (ADR-0022); missing values are null."""

    source: str
    station: str
    observed_at: datetime
    temperature_c: float | None
    dewpoint_c: float | None
    humidity_pct: float | None
    wind_speed_ms: float | None
    wind_gust_ms: float | None
    wind_dir_deg: float | None
    pressure_hpa: float | None
    sea_level_pressure_hpa: float | None
    visibility_m: float | None
    precip_last_hour_mm: float | None
    description: str | None
    qc: dict[str, str]
    revision: int

    @classmethod
    def of(cls, stored: StoredObservation) -> ObservationOut:
        record, values = stored.record, stored.record.values
        return cls(
            source=record.key.source,
            station=record.key.station,
            observed_at=record.key.observed_at,
            **{name: getattr(values, name) for name in VALUE_FIELDS},
            description=values.description,
            qc=dict(values.qc),
            revision=stored.revision,
        )


def create_app(settings: Settings | None = None, store: ObservationStore | None = None) -> FastAPI:
    cfg = settings or get_settings()
    db = store or ObservationStore.from_url(cfg.database_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await db.dispose()

    app = FastAPI(title="local-weather", version=cfg.app_version, lifespan=lifespan)

    def current_settings() -> Settings:
        return cfg

    @app.get("/healthz", response_model=Health, tags=["ops"])
    def healthz(cfg: Settings = Depends(current_settings)) -> Health:
        return Health(
            status="ok",
            version=cfg.app_version,
            environment=cfg.environment,
            provider_mode=cfg.provider_mode,
            database=cfg.database,
        )

    @app.get("/api/v1/location", response_model=Location, tags=["location"])
    def location(cfg: Settings = Depends(current_settings)) -> Location:
        public = public_projection(cfg.home)
        return Location(label=public.label, latitude=public.latitude, longitude=public.longitude)

    @app.get("/api/v1/observations", response_model=list[ObservationOut], tags=["observations"])
    async def list_observations(
        station: Annotated[str, Query(pattern=r"^[A-Z0-9]{3,8}$")],
        since: datetime | None = None,
        limit: Annotated[int, Query(ge=1, le=2000)] = 500,
    ) -> list[ObservationOut]:
        start = since or datetime.now(UTC) - DEFAULT_WINDOW
        start = start if start.tzinfo else start.replace(tzinfo=UTC)
        return [ObservationOut.of(s) for s in await db.observations_since(station, start, limit)]

    return app


app = create_app()
