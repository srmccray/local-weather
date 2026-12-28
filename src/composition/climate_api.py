"""Owner-only climate routes (TASK-0026), mounted on the guarded ``/api/v1`` router."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter
from pydantic import BaseModel

from almanac.climate_query import climate_today, water_year_today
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
    #: Hourly samples in today's rollup so far (TASK-0050).
    hours: int | None = None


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


class WaterYearPoint(BaseModel):
    date: date
    cumulative_mm: float
    normal_mm: float
    #: Where that day's rain came from (``cocorahs-greenbank``, ``nws-observed``, ``era5``).
    source: str | None


class WaterYearTotal(BaseModel):
    water_year: int
    total_mm: float


class WaterYearContext(BaseModel):
    wettest: WaterYearTotal
    driest: WaterYearTotal
    #: This year's to-date total among the same window of complete Coupeville years.
    rank: int
    of: int
    first_year: int
    last_year: int


class WaterYearOut(BaseModel):
    water_year: int
    start: date
    through: date
    series: list[WaterYearPoint]
    total_mm: float
    normal_to_date_mm: float
    percent_of_normal: int | None
    missing_days: int
    #: Days of rain per source.
    sources: dict[str, int]
    context: WaterYearContext | None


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

    @router.get("/water-year", response_model=WaterYearOut)
    async def water_year(date: date | None = None) -> WaterYearOut:
        """Rain from October 1 to ``date`` (default: local today), each day from CoCoRaHS
        Greenbank, else our rollups, else ERA5, against the Coupeville normal and its
        complete water years."""
        day = date or clock().astimezone(zone).date()
        return WaterYearOut(**await water_year_today(store, day))

    return router
