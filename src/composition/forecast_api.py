"""Owner-only forecast routes (TASK-0012), mounted on the guarded ``/api/v1`` router."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from forecasts.store import ForecastStore
from forecasts.vintages import VALUE_FIELDS, ForecastHour, Vintage, daily_summary, upcoming
from providers.open_meteo import MODELS

#: Public source name -> (stored source, default model, allowed models).
SOURCES: dict[str, tuple[str, str, frozenset[str]]] = {
    "nws": ("nws", "gridpoint", frozenset({"gridpoint"})),
    "open-meteo": ("open-meteo", "best_match", frozenset(MODELS)),
}
SourceName = Literal["nws", "open-meteo"]


class ForecastHourOut(BaseModel):
    """One forecast hour in SI units and UTC (ADR-0022); missing values are null."""

    valid_at: datetime
    temperature_c: float | None
    dewpoint_c: float | None
    humidity_pct: float | None
    wind_speed_ms: float | None
    wind_gust_ms: float | None
    wind_dir_deg: float | None
    precip_probability_pct: float | None
    precip_mm: float | None
    sky_cover_pct: float | None
    soil_temp_6cm_c: float | None = None

    @classmethod
    def of(cls, hour: ForecastHour) -> ForecastHourOut:
        return cls(valid_at=hour.valid_at, **{name: getattr(hour, name) for name in VALUE_FIELDS})


class ForecastDayOut(BaseModel):
    day: date
    temperature_min_c: float | None
    temperature_max_c: float | None
    precip_mm: float | None
    precip_probability_max_pct: float | None


class HourlyForecast(BaseModel):
    source: str
    model: str
    issued_at: datetime
    hours: list[ForecastHourOut]


class DailyForecast(BaseModel):
    source: str
    model: str
    issued_at: datetime
    days: list[ForecastDayOut]


def build_forecast_router(
    forecasts: ForecastStore, clock: Callable[[], datetime], zone: ZoneInfo
) -> APIRouter:
    router = APIRouter(prefix="/forecast", tags=["forecast"])

    async def latest(source: str, model: str | None) -> Vintage:
        stored, default, allowed = SOURCES[source]
        chosen = model or default
        if chosen not in allowed:
            raise HTTPException(422, f"unknown model {chosen!r} for source {source!r}")
        vintage = await forecasts.latest(stored, chosen)
        if vintage is None:
            raise HTTPException(404, f"no {source} forecast has been collected yet")
        return vintage

    @router.get("/hourly", response_model=HourlyForecast)
    async def hourly(
        source: SourceName = "nws",
        model: str | None = None,
        hours: Annotated[int, Query(ge=1, le=168)] = 48,
    ) -> HourlyForecast:
        """The latest vintage's hours from now on (TASK-0012)."""
        vintage = await latest(source, model)
        return HourlyForecast(
            source=source,
            model=vintage.model,
            issued_at=vintage.issued_at,
            hours=[ForecastHourOut.of(h) for h in upcoming(vintage, clock(), hours)],
        )

    @router.get("/daily", response_model=DailyForecast)
    async def daily(source: SourceName = "nws", model: str | None = None) -> DailyForecast:
        """Local-day rollup of the latest vintage for the next 7 days."""
        vintage = await latest(source, model)
        days = daily_summary(upcoming(vintage, clock(), 24 * 8), zone)[:7]
        return DailyForecast(
            source=source,
            model=vintage.model,
            issued_at=vintage.issued_at,
            days=[ForecastDayOut(**vars(d)) for d in days],
        )

    return router
