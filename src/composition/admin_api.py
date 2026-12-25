"""Owner-only storage report (TASK-0034), mounted on the guarded ``/api/v1`` router."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

import sqlalchemy as sa
from fastapi import APIRouter
from pydantic import BaseModel

import forecasts.tables  # noqa: F401 - registers the forecast tables on the shared metadata
import observations.tables  # noqa: F401 - and the observation tables
from core.sql import metadata
from forecasts.retention import WINDOW
from forecasts.store import ForecastStore


class TableStorage(BaseModel):
    table: str
    rows: int
    #: ``pg_total_relation_size`` on Postgres; null on SQLite.
    bytes: int | None


class StorageReport(BaseModel):
    tables: list[TableStorage]
    window_days: int
    forecast_hours_in_window: int
    forecast_hours_outside_window: int


def build_admin_router(forecasts: ForecastStore, clock: Callable[[], datetime]) -> APIRouter:
    router = APIRouter(prefix="/admin", tags=["admin"])

    @router.get("/storage", response_model=StorageReport)
    async def storage() -> StorageReport:
        """Row counts and sizes per table, and how much forecast history the prune job compacts."""
        tables = []
        async with forecasts.engine.connect() as conn:
            postgres = conn.dialect.name == "postgresql"
            for table in metadata.sorted_tables:
                rows = int(await conn.scalar(sa.select(sa.func.count()).select_from(table)) or 0)
                size = (
                    await conn.scalar(
                        sa.select(sa.func.pg_total_relation_size(sa.literal(table.name)))
                    )
                    if postgres
                    else None
                )
                tables.append(
                    TableStorage(
                        table=table.name, rows=rows, bytes=None if size is None else int(size)
                    )
                )
        split = await forecasts.storage(clock())
        return StorageReport(
            tables=tables,
            window_days=WINDOW.days,
            forecast_hours_in_window=split.hours_in_window,
            forecast_hours_outside_window=split.hours_outside_window,
        )

    return router
