"""Owner-only marine route (TASK-0024), mounted on the guarded ``/api/v1`` router."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from composition.alerts_api import AlertOut
from forecasts.alert_store import AlertStore
from forecasts.marine import ZONES, marine_doc
from forecasts.marine_store import MarineStore


class WindOut(BaseModel):
    direction: str | None
    min_kt: int
    max_kt: int
    gust_kt: int | None
    min_ms: float
    max_ms: float
    gust_ms: float | None


class WavesOut(BaseModel):
    min_ft: int
    max_ft: int
    min_m: float
    max_m: float


class MarinePeriodOut(BaseModel):
    number: int
    name: str
    text: str
    wind: WindOut | None
    waves: WavesOut | None


class MarineZoneOut(BaseModel):
    zone: str
    name: str
    issued_at: datetime | None
    periods: list[MarinePeriodOut]


class MarineHourOut(BaseModel):
    time: datetime
    wave_height_m: float | None
    wave_period_s: float | None
    wave_dir_deg: float | None
    sst_c: float | None
    #: Open-Meteo Marine is a model and says it is not for navigation.
    kind: Literal["model"]


class MarineOut(BaseModel):
    zones: list[MarineZoneOut]
    hours: list[MarineHourOut]
    #: Active alerts for PZZ133 or PZZ134, warnings first.
    alerts: list[AlertOut]


def build_marine_router(
    store: MarineStore, alerts: AlertStore, clock: Callable[[], datetime]
) -> APIRouter:
    router = APIRouter(prefix="/marine", tags=["marine"])

    @router.get("", response_model=MarineOut)
    async def marine() -> MarineOut:
        """Both zones' text forecast, the next 24 model hours and the marine alerts."""
        now = clock()
        active = [a for a in await alerts.active(now) if set(a.zones) & set(ZONES)]
        doc = marine_doc(await store.zones(), await store.hours(now - timedelta(hours=1)), [], now)
        return MarineOut(
            zones=[MarineZoneOut(**z) for z in doc["zones"]],
            hours=[MarineHourOut(**h) for h in doc["hours"]],
            alerts=[AlertOut.of(a) for a in active],
        )

    return router
