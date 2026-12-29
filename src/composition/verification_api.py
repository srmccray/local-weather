"""``GET /api/v1/verification`` (TASK-0057): the latest stored forecast scores."""

from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from analytics.store import VerificationStore


class VerificationWindow(BaseModel):
    start: date
    end: date
    days_with_pairs: int


class TemperatureScore(BaseModel):
    source: str
    model: str
    lead_h: int
    #: Mean absolute error and mean (forecast - observed), °C.
    mae_c: float
    bias_c: float
    n: int
    #: 1 is the lowest MAE at this lead; ``None`` while ``pending`` (fewer than 24 pairs).
    rank: int | None
    pending: bool


class RainScore(BaseModel):
    source: str
    model: str
    lead_h: int
    #: Mean of (PoP - outcome)^2, where an hour is wet at 0.25 mm or more (TASK-0058).
    brier: float
    #: 1 - brier / the base rate's own Brier score; ``None`` when every hour was alike.
    skill: float | None
    n: int
    wet: int
    rank: int | None
    pending: bool


class SourceModel(BaseModel):
    source: str
    model: str


class SelectionOut(BaseModel):
    #: ``temperature`` or ``rain_chance`` (TASK-0118, ADR-0035).
    variable: str
    source: str
    model: str
    #: Subtracted from the source's temperatures; 0 when below 0.3 °C, capped at 2 °C.
    bias_c: float
    #: Why: "best over the last 90 days", or why NWS is used instead.
    reason: str
    #: ``True`` when NWS is used because no source could be chosen.
    fallback: bool


class VerificationOut(BaseModel):
    computed_at: datetime
    window: VerificationWindow
    #: Airports the forecasts were scored against.
    stations: list[str]
    min_pairs: int
    temperature: list[TemperatureScore]
    rain: list[RainScore]
    #: Sources and models with no PoP field, so rain is not scored for them.
    rain_not_scored: list[SourceModel]
    #: Forecast hours skipped because the observed hour had no rain report.
    rain_skipped_hours: int
    #: The forecast source in use per variable, chosen nightly from these scores.
    selection: list[SelectionOut] = []


def build_verification_router(store: VerificationStore) -> APIRouter:
    router = APIRouter(prefix="/verification", tags=["verification"])

    @router.get("", response_model=VerificationOut)
    async def latest() -> VerificationOut:
        """The latest nightly run: MAE, bias and ``n`` per source, model and lead (24, 48,
        72 h), scored against the airport the history uses. ``404`` before the first run."""
        doc = await store.latest()
        if doc is None:
            raise HTTPException(404, "no verification run yet")
        return VerificationOut(**doc)

    return router
