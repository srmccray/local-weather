"""Owner-only tide route (TASK-0014), mounted on the guarded ``/api/v1`` router."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import BaseModel

from almanac.tide_store import TideStore
from almanac.tides import TideSnapshot, WaterLevel


class TideEventOut(BaseModel):
    time: datetime
    height_m: float
    kind: str


class LevelOut(BaseModel):
    time: datetime
    observed_m: float
    predicted_m: float
    surge_m: float

    @classmethod
    def of(cls, level: WaterLevel) -> LevelOut:
        return cls(
            time=level.time,
            observed_m=level.observed_m,
            predicted_m=level.predicted_m,
            surge_m=level.surge_m,
        )


class WaterLevelOut(BaseModel):
    station: str
    latest: LevelOut | None
    series: list[LevelOut]


class TidesOut(BaseModel):
    station: str
    extremes: list[TideEventOut]
    water_level: WaterLevelOut

    @classmethod
    def of(cls, snap: TideSnapshot) -> TidesOut:
        return cls(
            station=snap.station,
            extremes=[
                TideEventOut(time=e.time, height_m=e.height_m, kind=e.kind) for e in snap.extremes
            ],
            water_level=WaterLevelOut(
                station=snap.level_station,
                latest=LevelOut.of(snap.latest) if snap.latest else None,
                series=[LevelOut.of(w) for w in snap.series],
            ),
        )


def build_tides_router(store: TideStore, clock: Callable[[], datetime]) -> APIRouter:
    router = APIRouter(prefix="/tides", tags=["tides"])

    @router.get("", response_model=TidesOut)
    async def tides(days: Annotated[int, Query(ge=1, le=30)] = 2) -> TidesOut:
        """Greenbank high and low tides, and the last 24 h of Port Townsend surge."""
        return TidesOut.of(await store.snapshot(clock(), days))

    return router
