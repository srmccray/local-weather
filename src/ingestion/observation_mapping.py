"""Map normalized provider observations onto the observations aggregate."""

from __future__ import annotations

from datetime import datetime

from observations.aggregate import ObservationKey, ObservationRecord, ObservationValues
from providers.models import Observation


def to_record(observation: Observation, fetched_at: datetime) -> ObservationRecord:
    return ObservationRecord(
        key=ObservationKey(observation.source, observation.station, observation.observed_at),
        values=ObservationValues(
            temperature_c=observation.temperature_c,
            dewpoint_c=observation.dewpoint_c,
            humidity_pct=observation.humidity_pct,
            wind_speed_ms=observation.wind_speed_ms,
            wind_gust_ms=observation.wind_gust_ms,
            wind_dir_deg=observation.wind_dir_deg,
            pressure_hpa=observation.pressure_hpa,
            sea_level_pressure_hpa=observation.sea_level_pressure_hpa,
            visibility_m=observation.visibility_m,
            precip_last_hour_mm=observation.precip_last_hour_mm,
            description=observation.description,
            qc=tuple(sorted(observation.qc.items())),
        ),
        fetched_at=fetched_at,
    )
