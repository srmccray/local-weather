"""The planner's context (TASK-0084): almanac and alert values as plain spans and marks.

``forecasts`` may not import ``almanac`` (ADR-0014), so daylight and tides are turned into
``forecasts.planner`` values here. Daylight is at the town point (ADR-0021).
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from almanac.sun import solar_events
from almanac.tides import TideSnapshot
from core.location import TOWN_LAT, TOWN_LON
from forecasts.alerts import AlertRecord, ends_at
from forecasts.marine import ZONES
from forecasts.planner import WET_MM, Context, Span, TideTurn
from forecasts.vintages import ForecastHour
from observations.aggregate import StoredObservation


def daylight(start: datetime, end: datetime, zone: ZoneInfo) -> tuple[Span, ...]:
    """Sunrise to sunset for each local day from ``start`` to ``end``."""
    day, last = start.astimezone(zone).date(), end.astimezone(zone).date()
    spans = []
    while day <= last:
        sun = solar_events(day, TOWN_LAT, TOWN_LON)
        if sun.sunrise and sun.sunset:
            spans.append(Span(sun.sunrise, sun.sunset))
        day += timedelta(days=1)
    return tuple(spans)


def advisories(alerts: Sequence[AlertRecord], now: datetime, horizon: datetime) -> tuple[Span, ...]:
    """Each active alert for PZZ133/PZZ134, from its onset until it ends."""
    return tuple(
        Span(a.onset or a.effective or now, ends_at(a) or horizon)
        for a in alerts
        if set(a.zones) & set(ZONES)
    )


def wet_hours(observed: Sequence[StoredObservation]) -> tuple[datetime, ...]:
    """Observed hours with at least 0.25 mm in the hour."""
    return tuple(
        s.record.key.observed_at
        for s in observed
        if (s.record.values.precip_last_hour_mm or 0) >= WET_MM
    )


def planner_context(
    hours: Sequence[ForecastHour],
    observed: Sequence[StoredObservation],
    tides: TideSnapshot | None,
    alerts: Sequence[AlertRecord],
    now: datetime,
    zone: ZoneInfo,
) -> Context:
    horizon = max((h.valid_at for h in hours), default=now) + timedelta(hours=1)
    turns = tuple(TideTurn(e.time, e.kind == "high") for e in tides.extremes) if tides else ()
    return Context(
        daylight=daylight(now, horizon, zone),
        advisories=advisories(alerts, now, horizon),
        tides=turns,
        wet=wet_hours(observed),
    )
