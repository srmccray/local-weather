"""FastAPI composition root (ADR-0013, ADR-0014)."""

from __future__ import annotations

from fastapi import Depends, FastAPI
from pydantic import BaseModel

from core.location import public_projection
from core.settings import Settings, get_settings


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


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(title="local-weather", version=(settings or get_settings()).app_version)

    def current_settings() -> Settings:
        return settings or get_settings()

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

    return app


app = create_app()
