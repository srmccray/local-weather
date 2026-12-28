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


class VerificationOut(BaseModel):
    computed_at: datetime
    window: VerificationWindow
    #: Airports the forecasts were scored against.
    stations: list[str]
    min_pairs: int
    temperature: list[TemperatureScore]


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
