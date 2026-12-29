"""Per-source collection health (TASK-0011), shared by ``/api/v1/freshness`` and read models."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime

from almanac.kp_store import KpStore
from almanac.tide_store import PORT_TOWNSEND, TideStore
from forecasts.alert_store import AlertStore
from forecasts.marine_store import MarineStore
from forecasts.store import ForecastStore
from ingestion.scheduler_policy import SOURCES, Source, freshness
from observations.air_store import AirStore
from observations.store import ObservationStore


@dataclass(frozen=True)
class FreshnessEntry:
    source: str
    status: str
    last_success_at: datetime | None
    newest_observed_at: datetime | None


def newest_lookups(
    db: ObservationStore, forecasts: ForecastStore
) -> dict[str, Callable[[], Awaitable[datetime | None]]]:
    """Source name -> its newest record time: ``observed_at`` or a vintage's ``issued_at``."""
    return {
        "nws-observations": lambda: db.newest_observed_at("nws:"),
        "nws-forecast": lambda: forecasts.newest_issued_at("nws"),
        "open-meteo": lambda: forecasts.newest_issued_at("open-meteo"),
        "nws-alerts": AlertStore(db.engine).latest_fetch,
        # Predictions run a year ahead, so their freshness is the last successful fetch.
        "coops-tides": lambda: db.last_success("coops-tides"),
        "coops-water-level": lambda: TideStore(db.engine).newest_level_at(PORT_TOWNSEND),
        # CAMS runs two days ahead, so its freshness is the last successful fetch too.
        "open-meteo-air": lambda: db.last_success("open-meteo-air"),
        "airnow": lambda: AirStore(db.engine).newest("airnow"),
        # Zone text by its issue time; model waves run two days ahead (TASK-0024).
        "nws-marine": MarineStore(db.engine).newest_issued_at,
        "open-meteo-marine": lambda: db.last_success("open-meteo-marine"),
        # The forecast runs three days ahead, so its freshness is the newest fetch.
        "swpc-kp": KpStore(db.engine).newest_fetch,
    }


async def source_freshness(
    db: ObservationStore,
    forecasts: ForecastStore,
    now: datetime,
    sources: tuple[Source, ...] = SOURCES,
) -> list[FreshnessEntry]:
    newest_of = newest_lookups(db, forecasts)
    out = []
    for source in sources:
        newest = await newest_of[source.name]()
        out.append(
            FreshnessEntry(
                source=source.name,
                status=freshness(newest, now, source.fresh_for),
                last_success_at=await db.last_success(source.name),
                newest_observed_at=newest,
            )
        )
    return out
