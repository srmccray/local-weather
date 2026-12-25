"""Owner-only climate routes (TASK-0026), mounted on the guarded ``/api/v1`` router."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter
from pydantic import BaseModel

from almanac.climate_query import climate_today
from almanac.history_store import HistoryStore


class ClimateStation(BaseModel):
    id: str
    name: str
    #: The years this date has Coupeville records for, such as "1895–2020".
    period: str | None


class ClimateNormal(BaseModel):
    tmax_c: float | None
    tmin_c: float | None
    precip_mm: float | None


class ClimateRecord(BaseModel):
    value_c: float
    year: int
    #: Another year holds the same whole-°F value; ``year`` is the most recent.
    tied: bool


class ClimateRecords(BaseModel):
    high: ClimateRecord
    low: ClimateRecord
    years: int


class ClimateObserved(BaseModel):
    tmax_c: float | None
    tmin_c: float | None
    station: str | None


class ClimateTodayOut(BaseModel):
    date: date
    station: ClimateStation
    normal: ClimateNormal
    records: ClimateRecords | None
    observed: ClimateObserved
    departure_high_c: float | None
    departure_low_c: float | None
    #: ``high`` or ``low`` when today beats the record in whole °F.
    new_record: str | None


def build_climate_router(
    store: HistoryStore, clock: Callable[[], datetime], zone: ZoneInfo
) -> APIRouter:
    router = APIRouter(prefix="/climate", tags=["climate"])

    @router.get("/today", response_model=ClimateTodayOut)
    async def today(date: date | None = None) -> ClimateTodayOut:
        """``date`` (default: local today) against the Coupeville 1991–2020 normal and its
        records for that calendar date, with our own rollup as the observed values."""
        day = date or clock().astimezone(zone).date()
        return ClimateTodayOut(**await climate_today(store, day))

    return router
