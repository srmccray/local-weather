"""Roll up local today and yesterday after each collection (TASK-0025).

Reports arrive up to 2 h late, so yesterday is recomputed too. Rollups are written to
``daily_history`` as ``nws-observed``, in the collector's database session (ADR-0018).
"""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from almanac.history import OBSERVED, DailyRecord
from almanac.history_days import NWS_OBSERVED
from almanac.history_store import HistoryStore
from almanac.rollups import STATIONS, Sample, day_bounds, local_day, pick_station, roll_up
from observations.aggregate import StoredObservation
from observations.store import ObservationStore

#: Two local days of 5-minute reports would be 576; airports report far fewer.
ROWS_PER_STATION = 2000


def sample(observation: StoredObservation) -> Sample:
    key, values = observation.record.key, observation.record.values
    return Sample(
        time=key.observed_at,
        temperature_c=values.temperature_c,
        gust_ms=values.wind_gust_ms,
        wind_ms=values.wind_speed_ms,
        precip_mm=values.precip_last_hour_mm,
    )


async def roll_up_recent(
    db: ObservationStore, history: HistoryStore, now: datetime, zone: ZoneInfo
) -> int:
    """Write the rollups for local yesterday and today; returns how many days were written."""
    today = local_day(now, zone)
    days = (today - timedelta(days=1), today)
    since, _ = day_bounds(days[0], zone)
    reports = {
        station: [sample(o) for o in await db.observations_since(station, since, ROWS_PER_STATION)]
        for station in STATIONS
    }
    records = []
    for day in days:
        start, end = day_bounds(day, zone)
        on_day = {s: [r for r in rs if start <= r.time < end] for s, rs in reports.items()}
        station = pick_station(on_day)
        if station is None:
            continue
        r = roll_up(day, on_day[station])
        records.append(
            DailyRecord(
                NWS_OBSERVED,
                station,
                day,
                OBSERVED,
                r.tmax_c,
                r.tmin_c,
                r.precip_mm,
                None,
                r.gust_ms,
                (),
                r.tmean_c,
                r.hours,
            )  # fmt: skip
        )
    if records:
        await history.record(NWS_OBSERVED, records, through=today)
    return len(records)
