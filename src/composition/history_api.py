"""Owner-only daily history route (TASK-0016), mounted on the guarded ``/api/v1`` router."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from almanac.history import DailyRecord
from almanac.history_days import MAX_DAYS, days_doc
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


class SourceLabel(BaseModel):
    source: str
    station: str
    #: ``observed``, ``modelled``, or ``partial`` for a rollup under 18 hours (TASK-0050).
    kind: str
    #: Hourly samples behind a ``partial`` label.
    hours: int | None = None


class DaySources(BaseModel):
    temperature: SourceLabel | None
    precip: SourceLabel | None


class HistoryDayOut(BaseModel):
    """One local day by the history source rule (TASK-0025)."""

    date: date
    tmax_c: float | None
    tmin_c: float | None
    tmean_c: float | None
    precip_mm: float | None
    gust_ms: float | None
    #: Heating and cooling degree days against 65 °F, in °F-days.
    hdd: float | None
    cdd: float | None
    normal_tmax_c: float | None
    normal_tmin_c: float | None
    normal_precip_mm: float | None
    #: The mean of high and low minus the normal's, °C.
    anomaly_c: float | None
    sources: DaySources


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

    @router.get("/days", response_model=list[HistoryDayOut])
    async def days(start: date, end: date) -> list[HistoryDayOut]:
        """Each day from ``start`` to ``end`` (at most 400), oldest first: temperature and
        gust from our rollups, else ERA5, else Coupeville; rain from CoCoRaHS first."""
        if end < start or (end - start).days >= MAX_DAYS:
            raise HTTPException(422, f"start..end must be 1 to {MAX_DAYS} days")
        rows = days_doc(
            start, end, await store.between(start, end), await store.normals(COUPEVILLE_SID)
        )
        return [HistoryDayOut(**row) for row in rows]

    return router
