"""Owner-only air-quality route (TASK-0015), mounted on the guarded ``/api/v1`` router."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

from observations.air_store import AirStore
from observations.aqi import AirReading, AirSummary, category


class CurrentOut(BaseModel):
    aqi: int
    category: str
    color: str
    kind: str
    source: str
    time: datetime
    dominant: str | None
    site: str | None


class ReadingOut(BaseModel):
    time: datetime
    parameter: str
    aqi: int
    category: str
    color: str
    concentration: float | None
    site: str | None

    @classmethod
    def of(cls, r: AirReading) -> ReadingOut:
        name, color = category(r.aqi or 0)
        return cls(
            time=r.time,
            parameter=r.parameter,
            aqi=r.aqi or 0,
            category=name,
            color=color,
            concentration=r.concentration,
            site=r.site,
        )


class AirQualityOut(BaseModel):
    current: CurrentOut | None
    pollutants: list[ReadingOut]
    hourly: list[ReadingOut]

    @classmethod
    def of(cls, summary: AirSummary) -> AirQualityOut:
        now = summary.current
        return cls(
            current=CurrentOut.model_validate(now, from_attributes=True) if now else None,
            pollutants=[ReadingOut.of(r) for r in summary.pollutants],
            hourly=[ReadingOut.of(r) for r in summary.hourly],
        )


def build_air_router(store: AirStore, clock: Callable[[], datetime]) -> APIRouter:
    router = APIRouter(prefix="/air-quality", tags=["air-quality"])

    @router.get("", response_model=AirQualityOut)
    async def air_quality() -> AirQualityOut:
        """US AQI now (AirNow when recent, else the CAMS model) and the next 24 hours."""
        return AirQualityOut.of(await store.summary(clock()))

    return router
