"""Split an Open-Meteo multi-model response into one vintage per model (TASK-0049).

Open-Meteo does not report the model run, so a vintage is issued at its collection
slot and identified by a content hash: a slot whose hours match the model's latest
stored vintage adds nothing (ADR-0023).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

from forecasts.vintages import VALUE_FIELDS, ForecastHour, Vintage

SOURCE = "open-meteo"
SLOT = timedelta(hours=3)
#: Open-Meteo variable -> ForecastHour field. Units come back SI (wind_speed_unit=ms).
VARIABLES: dict[str, str] = {
    "temperature_2m": "temperature_c",
    "dew_point_2m": "dewpoint_c",
    "relative_humidity_2m": "humidity_pct",
    "precipitation": "precip_mm",
    "precipitation_probability": "precip_probability_pct",
    "wind_speed_10m": "wind_speed_ms",
    "wind_gusts_10m": "wind_gust_ms",
    "wind_direction_10m": "wind_dir_deg",
    "cloud_cover": "sky_cover_pct",
    "soil_temperature_6cm": "soil_temp_6cm_c",
}
#: Fields Open-Meteo derives from ensemble data rather than the model run itself; it
#: fills them past a short-range model's horizon (HRRR's 168 h against its 61 h of
#: temperature on 2026-12-25), so they never make an hour belong to a model.
DERIVED = frozenset({"precip_probability_pct"})


def collection_slot(now: datetime) -> datetime:
    """``now`` floored to its 3-hour UTC slot."""
    if now.tzinfo is None:
        raise ValueError("collection times must be timezone-aware")
    utc = now.astimezone(UTC)
    return utc.replace(hour=utc.hour - utc.hour % 3, minute=0, second=0, microsecond=0)


def parse_hour(text: str) -> datetime:
    """Open-Meteo's ``timezone=GMT`` times carry no offset; they are UTC."""
    moment = datetime.fromisoformat(text)
    if moment.tzinfo is not None:
        return moment.astimezone(UTC)
    return moment.replace(tzinfo=UTC)


def model_hours(hourly: Mapping[str, Sequence[Any]], model: str) -> tuple[ForecastHour, ...]:
    """The model's hours: those where at least one of its own (non-derived) values is set."""
    times = [parse_hour(t) for t in hourly.get("time", ())]
    columns = {
        field: list(hourly.get(f"{variable}_{model}") or [None] * len(times))
        for variable, field in VARIABLES.items()
    }
    out: list[ForecastHour] = []
    for i, valid_at in enumerate(times):
        values = {field: _number(column[i]) for field, column in columns.items()}
        if any(v is not None for f, v in values.items() if f not in DERIVED):
            out.append(ForecastHour(valid_at, **values))
    return tuple(out)


def split_models(
    payload: Mapping[str, Any], models: Iterable[str], issued_at: datetime, fetched_at: datetime
) -> list[Vintage]:
    """One vintage per model that has at least one value."""
    hourly = payload.get("hourly") or {}
    vintages = [
        Vintage(SOURCE, model, issued_at, fetched_at, model_hours(hourly, model))
        for model in models
    ]
    return [v for v in vintages if v.hours]


def content_hash(hours: Iterable[ForecastHour]) -> str:
    """SHA-256 over the hours sorted by ``valid_at``: order-independent, value-sensitive."""
    rows = sorted(
        [h.valid_at.astimezone(UTC).isoformat(), *(getattr(h, f) for f in VALUE_FIELDS)]
        for h in hours
    )
    return hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()


def _number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    return float(value)
