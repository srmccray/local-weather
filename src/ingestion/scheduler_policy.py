"""Pure collection policy (TASK-0011): which sources are due, and how fresh their data is.

One hourly schedule drives every source; cadence lives here as data, so changing it
needs no infrastructure change. All times are timezone-aware UTC, so DST never shifts
a cadence.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from core.settings import Settings

#: EventBridge Scheduler fires within a minute or so of the hour; a run that lands a
#: little early must not skip a whole cadence.
JITTER = timedelta(minutes=10)

#: Observations older than this mark a source stale (NWS publishes up to ~2 h late).
FRESH_FOR = timedelta(hours=3)


@dataclass(frozen=True)
class Source:
    name: str
    cadence: timedelta
    #: How old its newest record may get before freshness reports ``stale``.
    fresh_for: timedelta = FRESH_FOR


#: Later tasks append air-quality and tide sources here. NWS reissues the grid every
#: hour or so, but can go a few hours without a new ``updateTime``.
SOURCES: tuple[Source, ...] = (
    Source("nws-observations", timedelta(hours=1)),
    Source("nws-forecast", timedelta(hours=1), fresh_for=timedelta(hours=6)),
    # About 8 calls a day, far under Open-Meteo's free non-commercial tier (TASK-0049).
    Source("open-meteo", timedelta(hours=3), fresh_for=timedelta(hours=9)),
    # Freshness by the latest fetch, so an empty feed is still "fresh" (TASK-0013).
    Source("nws-alerts", timedelta(hours=1), fresh_for=timedelta(hours=3)),
    # Tide predictions are deterministic: one year-long fetch a day (TASK-0014, TASK-0021).
    Source("coops-tides", timedelta(hours=24), fresh_for=timedelta(hours=36)),
    Source("coops-water-level", timedelta(hours=1), fresh_for=timedelta(hours=3)),
    Source("open-meteo-air", timedelta(hours=1), fresh_for=timedelta(hours=3)),
    # Only with AIRNOW_API_KEY (TASK-0015); without it the source does not exist at all.
    Source("airnow", timedelta(hours=1), fresh_for=timedelta(hours=3)),
    # NWS issues the coastal waters forecast about four times a day (TASK-0024).
    Source("nws-marine", timedelta(hours=3), fresh_for=timedelta(hours=9)),
    Source("open-meteo-marine", timedelta(hours=3), fresh_for=timedelta(hours=9)),
    # SWPC's 3-day Kp forecast updates through the day in 3-hour periods (TASK-0122).
    Source("swpc-kp", timedelta(hours=3), fresh_for=timedelta(hours=9)),
)


def _require_aware(*moments: datetime | None) -> None:
    for moment in moments:
        if moment is not None and moment.tzinfo is None:
            raise ValueError("collection times must be timezone-aware")


def due(last_success: datetime | None, now: datetime, cadence: timedelta) -> bool:
    """Due when never run, or when at least ``cadence - JITTER`` has passed."""
    _require_aware(last_success, now)
    if last_success is None:
        return True
    return now - last_success >= cadence - JITTER


def catch_up_due(
    newest_status: str | None, last_success: datetime | None, now: datetime, cadence: timedelta
) -> bool:
    """The :05 catch-up (TASK-0109, ADR-0033 §4) runs a source only when its newest run
    failed and it is otherwise due. A source caught up at :05 is due again at the next
    :00, because 55 minutes clears ``cadence - JITTER`` for every hourly source."""
    return newest_status == "failed" and due(last_success, now, cadence)


def freshness(newest: datetime | None, now: datetime, fresh_for: timedelta = FRESH_FOR) -> str:
    """``never`` without data, ``fresh`` while the newest record is younger than ``fresh_for``."""
    _require_aware(newest, now)
    if newest is None:
        return "never"
    return "fresh" if now - newest < fresh_for else "stale"


def sources_for(settings: Settings) -> tuple[Source, ...]:
    """The sources this deployment runs: ``airnow`` only when its key is configured."""
    return tuple(s for s in SOURCES if s.name != "airnow" or settings.airnow_api_key)
