"""Provider ports (ADR-0020). Adapters implement these; ingestion depends only on them."""

from __future__ import annotations

from typing import Protocol

from providers.models import Alert, ForecastPeriod, Observation


class ObservationSource(Protocol):
    async def latest_observation(self, station: str) -> Observation: ...


class ForecastSource(Protocol):
    async def hourly_forecast(self) -> list[ForecastPeriod]: ...

    async def daily_forecast(self) -> list[ForecastPeriod]: ...


class AlertSource(Protocol):
    async def active_alerts(self, zone: str | tuple[str, ...]) -> list[Alert]: ...
