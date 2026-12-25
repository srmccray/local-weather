"""Owner-only daily history route (TASK-0016), mounted on the guarded ``/api/v1`` router."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter
from pydantic import BaseModel

from almanac.history import DailyRecord
from almanac.history_store import HistoryStore
from ingestion.backfill import COUPEVILLE_SID


class DailyRecordOut(BaseModel):
    source: str
    station: str
    kind: str
    tmax_c: float | None
    tmin_c: float | None
    precip_mm: float | None
    snow_mm: float | None
    wind_max_ms: float | None
    flags: list[str]

    @classmethod
    def of(cls, r: DailyRecord) -> DailyRecordOut:
        fields = {k: getattr(r, k) for k in cls.model_fields if k != "flags"}
        return cls(**fields, flags=list(r.flags))


class NormalOut(BaseModel):
    station: str
    tmax_c: float | None
    tmin_c: float | None
    precip_mm: float | None


class DailyHistoryOut(BaseModel):
    date: date
    records: list[DailyRecordOut]
    normal: NormalOut | None


def build_history_router(store: HistoryStore) -> APIRouter:
    router = APIRouter(prefix="/history", tags=["history"])

    @router.get("/daily", response_model=DailyHistoryOut)
    async def daily(date: date) -> DailyHistoryOut:
        """Every source's row for ``date``, labelled ``modelled`` or ``observed``, and the
        Coupeville 1991-2020 normal for that month and day."""
        normal = await store.normal(COUPEVILLE_SID, date.month, date.day)
        return DailyHistoryOut(
            date=date,
            records=[DailyRecordOut.of(r) for r in await store.day(date)],
            normal=NormalOut.model_validate(normal, from_attributes=True) if normal else None,
        )

    return router
