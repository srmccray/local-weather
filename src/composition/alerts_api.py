"""Owner-only alert routes (TASK-0013), mounted on the guarded ``/api/v1`` router."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import BaseModel

from forecasts.alert_store import AlertStore
from forecasts.alerts import AlertRecord


class AlertOut(BaseModel):
    id: str
    event: str
    severity: str
    urgency: str
    certainty: str
    message_type: str
    headline: str | None
    description: str | None
    instruction: str | None
    area: str
    zones: list[str]
    references: list[str]
    sent: datetime | None
    onset: datetime | None
    ends: datetime | None
    expires: datetime | None

    @classmethod
    def of(cls, alert: AlertRecord) -> AlertOut:
        return cls(
            **{
                name: getattr(alert, name)
                for name in cls.model_fields
                if name not in {"zones", "references"}
            },
            zones=list(alert.zones),
            references=list(alert.references),
        )


def build_alerts_router(store: AlertStore, clock: Callable[[], datetime]) -> APIRouter:
    router = APIRouter(prefix="/alerts", tags=["alerts"])

    @router.get("", response_model=list[AlertOut])
    async def list_alerts(
        active: bool = True,
        since: datetime | None = None,
        limit: Annotated[int, Query(ge=1, le=500)] = 100,
    ) -> list[AlertOut]:
        """``active=true``: warnings first, as the banner shows them. Otherwise the history."""
        if active:
            return [AlertOut.of(a) for a in await store.active(clock())]
        start = since if since is None or since.tzinfo else since.replace(tzinfo=UTC)
        return [AlertOut.of(a) for a in await store.history(start, limit)]

    return router
