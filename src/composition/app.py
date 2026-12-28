"""FastAPI composition root (ADR-0013, ADR-0014)."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

import httpx
from fastapi import APIRouter, Depends, FastAPI, Query, Response
from identity_client import JWTVerifier
from pydantic import BaseModel

from almanac.history_store import HistoryStore
from almanac.tide_store import TideStore
from analytics.store import VerificationStore
from composition.admin_api import build_admin_router
from composition.air_api import build_air_router
from composition.alerts_api import build_alerts_router
from composition.almanac_api import build_almanac_router
from composition.auth_bff import build_auth_router, build_verifier, owner_dependency
from composition.climate_api import build_climate_router
from composition.explorer_api import build_explorer_router
from composition.explorer_raw import build_raw_router
from composition.forecast_api import build_forecast_router
from composition.history_api import build_history_router
from composition.marine_api import build_marine_router
from composition.runtime_config import get_settings
from composition.site_keys import KeyRingSource, key_ring_source
from composition.tides_api import build_tides_router
from composition.verification_api import build_verification_router
from core.location import PUBLIC_LABEL
from core.problems import register_problem_handlers
from core.settings import Settings
from forecasts.alert_store import AlertStore
from forecasts.marine_store import MarineStore
from forecasts.store import ForecastStore
from ingestion import freshness
from ingestion.archive import archive_from_url
from ingestion.scheduler_policy import sources_for
from observations.aggregate import VALUE_FIELDS, StoredObservation
from observations.air_store import AirStore
from observations.explore_store import ExploreStore
from observations.store import ObservationStore

DEFAULT_WINDOW = timedelta(hours=24)


class Location(BaseModel):
    """The configured home point, for the signed-in owner only (ADR-0021, ADR-0026)."""

    label: str
    latitude: float
    longitude: float
    precision: Literal["exact"] = "exact"
    elevation_m: float | None = None


class Health(BaseModel):
    status: str
    version: str
    environment: str
    provider_mode: str
    database: str
    # Present only for ?check_db=true: "ok" or "error" (platform-ci smoke contract).
    db: str | None = None


class SourceFreshness(BaseModel):
    """Collection health for one source: ``fresh``, ``stale`` or ``never``."""

    source: str
    status: str
    last_success_at: datetime | None
    newest_observed_at: datetime | None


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


def create_app(
    settings: Settings | None = None,
    store: ObservationStore | None = None,
    verifier: JWTVerifier | None = None,
    identity_transport: httpx.AsyncBaseTransport | None = None,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    site_keys: KeyRingSource | None = None,
) -> FastAPI:
    cfg = settings or get_settings()
    db = store or ObservationStore.from_url(cfg.database_url)
    forecasts = ForecastStore(db.engine)
    jwt = verifier or build_verifier(cfg, identity_transport)
    require_owner = owner_dependency(cfg, jwt)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await db.dispose()

    app = FastAPI(title="local-weather", version=cfg.app_version, lifespan=lifespan)
    register_problem_handlers(app)
    keys = site_keys or key_ring_source(cfg)
    app.include_router(build_auth_router(cfg, jwt, require_owner, keys, identity_transport, clock))

    @app.get("/healthz", response_model=Health, response_model_exclude_none=True, tags=["ops"])
    async def healthz(response: Response, check_db: bool = False) -> Health:
        """Liveness. Only ``check_db=true`` touches (and so wakes) the database."""
        db_state = None
        if check_db:
            db_state = "ok" if await db.ping() else "error"
            if db_state == "error":
                response.status_code = 503
        return Health(
            status="degraded" if db_state == "error" else "ok",
            version=cfg.app_version,
            environment=cfg.environment,
            provider_mode=cfg.provider_mode,
            database=cfg.database,
            db=db_state,
        )

    # Every data route needs the owner (ADR-0026): the execute-api URL bypasses the edge gate.
    owner_api = APIRouter(prefix="/api/v1", dependencies=[Depends(require_owner)])

    @owner_api.get("/location", response_model=Location, tags=["location"])
    async def location() -> Location:
        home = cfg.home
        return Location(
            label=PUBLIC_LABEL,
            latitude=home.latitude,
            longitude=home.longitude,
            elevation_m=home.elevation_m,
        )

    @owner_api.get("/observations", response_model=list[ObservationOut], tags=["observations"])
    async def list_observations(
        station: Annotated[str, Query(pattern=r"^[A-Z0-9]{3,8}$")],
        since: datetime | None = None,
        limit: Annotated[int, Query(ge=1, le=2000)] = 500,
    ) -> list[ObservationOut]:
        start = since or datetime.now(UTC) - DEFAULT_WINDOW
        start = start if start.tzinfo else start.replace(tzinfo=UTC)
        return [ObservationOut.of(s) for s in await db.observations_since(station, start, limit)]

    @owner_api.get("/freshness", response_model=list[SourceFreshness], tags=["observations"])
    async def source_freshness() -> list[SourceFreshness]:
        """Last successful run and newest record per source (TASK-0011)."""
        entries = await freshness.source_freshness(db, forecasts, clock(), sources_for(cfg))
        return [SourceFreshness(**vars(entry)) for entry in entries]

    owner_api.include_router(build_forecast_router(forecasts, clock, cfg.zone))
    owner_api.include_router(build_admin_router(forecasts, clock))
    owner_api.include_router(build_alerts_router(AlertStore(db.engine), clock))
    owner_api.include_router(build_tides_router(TideStore(db.engine), clock))
    owner_api.include_router(
        build_marine_router(MarineStore(db.engine), AlertStore(db.engine), clock)
    )
    owner_api.include_router(build_air_router(AirStore(db.engine), clock))
    owner_api.include_router(build_history_router(HistoryStore(db.engine)))
    owner_api.include_router(build_climate_router(HistoryStore(db.engine), clock, cfg.zone))
    owner_api.include_router(build_almanac_router(clock, cfg.zone))
    owner_api.include_router(build_verification_router(VerificationStore(db.engine)))
    owner_api.include_router(
        build_explorer_router(ExploreStore(db.engine), HistoryStore(db.engine))
    )
    owner_api.include_router(
        build_raw_router(
            ExploreStore(db.engine),
            HistoryStore(db.engine),
            archive_from_url(cfg.archive_url),
            cfg.home,
        )
    )
    app.include_router(owner_api)
    return app


app = create_app()
