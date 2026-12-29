"""Dashboard read models (TASK-0031): pure rendering of the static JSON under ``/data/``.

Page views read these from the edge, so they never wake the database (ADR-0018).
Every document carries the town point, never the home (ADR-0026).
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from almanac.night_sky import tonight as tonight_sky
from almanac.sky import next_moon_phases, sky_days
from almanac.tides import TideSnapshot, WaterLevel, is_king
from core.location import TOWN_LAT, TOWN_LON, TOWN_POINT
from forecasts.alerts import AlertRecord, digest
from forecasts.frost import frost, frost_doc, night
from forecasts.marine import MarineHour, MarinePeriod, marine_doc
from forecasts.periods import NarrativePeriod, outlook, period_doc
from forecasts.planner import planner_doc
from forecasts.summary import TideMark, summarise, summary_doc
from forecasts.vintages import VALUE_FIELDS as FORECAST_FIELDS
from forecasts.vintages import Vintage, daily_summary, upcoming
from ingestion.forecast_docs import days_with_nws, hours_with_nws
from ingestion.freshness import FreshnessEntry
from ingestion.now_summary import STATION_NAMES, today
from ingestion.planner_context import planner_context
from observations.aggregate import VALUE_FIELDS as OBSERVATION_FIELDS
from observations.aggregate import StoredObservation
from observations.aqi import AirReading, AirSummary, category

SCHEMA = 1
NAMES = (
    "now.json",
    "hourly.json",
    "planner.json",
    "daily.json",
    "alerts.json",
    "tides.json",
    "air.json",
    "almanac.json",
    "marine.json",
    "history.json",
    "climate.json",
    "garden.json",
)
ALMANAC_DAYS = 8  # today and the next 7
TIDE_DAYS = 7
HISTORY_DAYS = 366  # the heatmap's rolling year, today included
#: The airports; the 5-minute CWOP station is primary only when none of them is fresh.
PRIMARY_CANDIDATES = ("K0S9", "KNUW", "KPAE")
PRIMARY_MAX_AGE = timedelta(minutes=90)
HISTORY = timedelta(hours=24)
#: The alert fields the dashboard uses; ``first_seen_at``/``last_seen_at`` stay private.
ALERT_FIELDS = (
    "id",
    "event",
    "severity",
    "urgency",
    "certainty",
    "message_type",
    "headline",
    "description",
    "instruction",
    "area",
    "zones",
    "references",
    "sent",
    "onset",
    "ends",
    "expires",
)
FORECAST_HOURS = 48
FORECAST_DAYS = 7


@dataclass(frozen=True)
class ReadModelInputs:
    #: Station -> its observations in the past 24 h, oldest first.
    history: Mapping[str, Sequence[StoredObservation]]
    #: The forecast shown: NWS blended with the chosen sources (TASK-0119).
    vintage: Vintage | None
    sources: Sequence[FreshnessEntry] = field(default_factory=tuple)
    #: The active alerts in display order (TASK-0013).
    alerts: Sequence[AlertRecord] = field(default_factory=tuple)
    #: Upcoming extremes and recent surge (TASK-0014); ``None`` before any tide fetch.
    tides: TideSnapshot | None = None
    #: Current and next-day air quality (TASK-0015); ``None`` before any fetch.
    air: AirSummary | None = None
    #: The latest NWS 12-hour narrative (TASK-0019).
    periods: Sequence[NarrativePeriod] = field(default_factory=tuple)
    #: Marine zone text by zone and model wave hours (TASK-0024).
    marine_zones: Mapping[str, Sequence[MarinePeriod]] = field(default_factory=dict)
    marine_hours: Sequence[MarineHour] = field(default_factory=tuple)
    #: The last 366 local days by the history source rule (TASK-0025), oldest first.
    history_days: Sequence[Mapping[str, Any]] = field(default_factory=tuple)
    #: ``missing``, ``overdue`` and ``era5_through`` (TASK-0051).
    history_coverage: Mapping[str, Any] = field(default_factory=dict)
    #: Today against normal and the Coupeville records, plus this month (TASK-0026).
    climate: Mapping[str, Any] = field(default_factory=dict)
    #: Degree days and chill hours to date (TASK-0082).
    garden: Mapping[str, Any] = field(default_factory=dict)
    #: NWS's own forecast, kept beside the blend; ``None`` means ``vintage`` is NWS's.
    nws: Vintage | None = None
    #: The chosen source per variable (TASK-0119), from ``ingestion.forecast_docs``.
    selection: Sequence[Mapping[str, Any]] = field(default_factory=tuple)
    #: SWPC Kp periods as ``(start, kp)`` around tonight (TASK-0124), oldest first.
    kp: Sequence[tuple[datetime, float]] = field(default_factory=tuple)


def observation_doc(stored: StoredObservation) -> dict[str, Any]:
    """The same fields as the API's ``ObservationOut``."""
    record, values = stored.record, stored.record.values
    return {
        "source": record.key.source,
        "station": record.key.station,
        "observed_at": record.key.observed_at,
        **{name: getattr(values, name) for name in OBSERVATION_FIELDS},
        "description": values.description,
        "qc": dict(values.qc),
        "revision": stored.revision,
    }


def latest_by_station(
    history: Mapping[str, Sequence[StoredObservation]],
) -> dict[str, StoredObservation]:
    return {
        station: max(rows, key=lambda s: s.record.key.observed_at)
        for station, rows in history.items()
        if rows
    }


def primary_station(latest: Mapping[str, StoredObservation], now: datetime) -> str | None:
    """The freshest airport under 90 minutes old, otherwise the freshest station of all."""

    def observed(station: str) -> datetime:
        return latest[station].record.key.observed_at

    fresh = [s for s in PRIMARY_CANDIDATES if s in latest and now - observed(s) < PRIMARY_MAX_AGE]
    pool = fresh or sorted(latest)
    return max(pool, key=observed) if pool else None


def envelope(generated_at: datetime, sources: Sequence[FreshnessEntry]) -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "generated_at": generated_at,
        "location": {
            "label": TOWN_POINT.label,
            "latitude": TOWN_POINT.latitude,
            "longitude": TOWN_POINT.longitude,
        },
        "sources": [vars(entry) for entry in sources],
    }


def alert_doc(alert: AlertRecord) -> dict[str, Any]:
    doc = {name: getattr(alert, name) for name in ALERT_FIELDS}
    doc["zones"], doc["references"] = list(alert.zones), list(alert.references)
    return doc


def alerts_document(
    alerts: Sequence[AlertRecord], generated_at: datetime, sources: Sequence[FreshnessEntry]
) -> bytes:
    """``alerts.json``: the active set in display order, and its digest (TASK-0033)."""
    return encode(
        {
            **envelope(generated_at, sources),
            "digest": digest(alerts),
            "alerts": [alert_doc(a) for a in alerts],
        }
    )


def render(inputs: ReadModelInputs, generated_at: datetime, zone: ZoneInfo) -> dict[str, bytes]:
    latest = latest_by_station(inputs.history)
    primary = primary_station(latest, generated_at)
    common = envelope(generated_at, inputs.sources)
    since = generated_at - HISTORY
    past = [
        observation_doc(s)
        for s in (inputs.history.get(primary, ()) if primary else ())
        if s.record.key.observed_at >= since
    ]
    vintage = inputs.vintage
    ahead = upcoming(vintage, generated_at, 24 * (FORECAST_DAYS + 1)) if vintage else ()
    own = inputs.nws or vintage
    nws_ahead = upcoming(own, generated_at, 24 * (FORECAST_DAYS + 1)) if own else ()
    tonight = night(generated_at, zone)
    frost_tonight = frost(ahead, *tonight) if vintage else None
    forecast_meta = (
        {"source": vintage.source, "model": vintage.model, "issued_at": vintage.issued_at}
        if vintage
        else None
    )
    docs = {
        "now.json": {
            **common,
            "primary": primary,
            "stations": {station: observation_doc(s) for station, s in latest.items()},
            "station_names": STATION_NAMES,
            "today": vars(
                today(inputs.history.get(primary, ()) if primary else (), generated_at, zone)
            ),
            "summary": summary_doc(
                summarise(
                    ahead, inputs.alerts, tide_marks(inputs.tides), generated_at, frost_tonight
                )
                if vintage
                else (),
                forecast_meta,
            ),
            "frost": frost_doc(frost_tonight, *tonight) if frost_tonight else None,
        },
        "hourly.json": {
            **common,
            "station": primary,
            "observations": past,
            "forecast": forecast_meta,
            "selection": list(inputs.selection),
            "hours": hours_with_nws([_hour(h) for h in ahead[:FORECAST_HOURS]], nws_ahead),
        },
        "daily.json": {
            **common,
            "forecast": forecast_meta,
            "selection": list(inputs.selection),
            "days": days_with_nws(
                outlook(daily_summary(ahead, zone)[:FORECAST_DAYS], inputs.periods, zone),
                daily_summary(nws_ahead, zone),
            ),
            "periods": [period_doc(p) for p in inputs.periods],
        },
    }
    files = {name: encode(doc) for name, doc in docs.items()}
    files["alerts.json"] = alerts_document(inputs.alerts, generated_at, inputs.sources)
    files["tides.json"] = encode({**common, **tides_doc(inputs.tides)})
    files["air.json"] = encode({**common, **air_doc(inputs.air)})
    marine = marine_doc(
        inputs.marine_zones,
        inputs.marine_hours,
        [alert_doc(a) for a in inputs.alerts],
        generated_at,
    )
    files["marine.json"] = encode({**common, **marine})
    files["history.json"] = encode(
        {**common, "days": list(inputs.history_days), "coverage": dict(inputs.history_coverage)}
    )
    files["climate.json"] = encode({**common, **inputs.climate})
    files["garden.json"] = encode({**common, **inputs.garden})
    observed = inputs.history.get(primary, ()) if primary else ()
    context = planner_context(ahead, observed, inputs.tides, inputs.alerts, generated_at, zone)
    files["planner.json"] = encode({**common, **planner_doc(ahead, context, generated_at)})
    local_today = generated_at.astimezone(zone).date()
    files["almanac.json"] = encode(
        {
            **common,
            "days": sky_days(local_today, ALMANAC_DAYS, zone),
            "next_phases": next_moon_phases(generated_at),
            "tonight": tonight_sky(
                generated_at,
                zone,
                TOWN_LAT,
                TOWN_LON,
                {h.valid_at: h.sky_cover_pct for h in ahead},
                inputs.kp,
            ),
        }
    )
    return files


def tide_marks(snap: TideSnapshot | None) -> list[TideMark]:
    """Tide extremes as plain values for ``forecasts.summary`` (ADR-0014)."""
    if snap is None:
        return []
    return [TideMark(e.time, e.height_m, is_king(e, snap.king_threshold_m)) for e in snap.extremes]


def _reading(r: AirReading) -> dict[str, Any]:
    name, color = category(r.aqi or 0)
    return {
        "time": r.time,
        "parameter": r.parameter,
        "aqi": r.aqi,
        "category": name,
        "color": color,
        "concentration": r.concentration,
        "site": r.site,
    }


def air_doc(summary: AirSummary | None) -> dict[str, Any]:
    """The ``GET /api/v1/air-quality`` shape."""
    if summary is None:
        return {"current": None, "pollutants": [], "hourly": []}
    return {
        "current": vars(summary.current) if summary.current else None,
        "pollutants": [_reading(r) for r in summary.pollutants],
        "hourly": [_reading(r) for r in summary.hourly],
    }


def _level(level: WaterLevel) -> dict[str, Any]:
    return {
        "time": level.time,
        "observed_m": level.observed_m,
        "predicted_m": level.predicted_m,
        "surge_m": level.surge_m,
    }


def tides_doc(snap: TideSnapshot | None) -> dict[str, Any]:
    """The ``GET /api/v1/tides`` shape; empty lists until the first tide fetch."""
    if snap is None:
        return {"station": None, "extremes": [], "king_threshold_m": None, "water_level": None}
    return {
        "station": snap.station,
        "extremes": [{**vars(e), "king": is_king(e, snap.king_threshold_m)} for e in snap.extremes],
        "king_threshold_m": snap.king_threshold_m,
        "water_level": {
            "station": snap.level_station,
            "latest": _level(snap.latest) if snap.latest else None,
            "series": [_level(w) for w in snap.series],
        },
    }


def encode(doc: Mapping[str, Any]) -> bytes:
    """Compact, key-sorted JSON: the same inputs always give the same bytes."""
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), default=_default).encode()


def _hour(hour: Any) -> dict[str, Any]:
    return {"valid_at": hour.valid_at, **{name: getattr(hour, name) for name in FORECAST_FIELDS}}


def _default(value: Any) -> str:
    if isinstance(value, datetime):
        return value.isoformat()
    if hasattr(value, "isoformat"):
        return str(value.isoformat())
    raise TypeError(f"not JSON serializable: {type(value).__name__}")
