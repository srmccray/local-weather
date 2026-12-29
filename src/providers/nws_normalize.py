"""Pure NWS payload normalization (ADR-0022): SI units, UTC, missing stays None."""

from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from providers.models import Alert, ForecastPeriod, GridPoint, Observation

KMH_PER_MS = 3.6
MS_PER_MPH = 0.44704
MS_PER_KNOT = 1852 / 3600
COMPASS = ("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
           "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW")  # fmt: skip
QC_MISSING = {"Z"}  # NWS "no QC applied"; other codes (V, C, S, X, Q, ...) are kept
_SPEED = re.compile(r"(\d+(?:\.\d+)?)")

Json = Mapping[str, Any]


def kmh_to_ms(kmh: float) -> float:
    return kmh / KMH_PER_MS


def ms_to_kmh(ms: float) -> float:
    return ms * KMH_PER_MS


def f_to_c(fahrenheit: float) -> float:
    return (fahrenheit - 32) * 5 / 9


def to_si(value: float, unit_code: str) -> float:
    """Convert a WMO-unit value to this app's canonical unit for its dimension."""
    unit = unit_code.rpartition(":")[2]
    match unit:
        case "degC" | "m_s-1" | "m" | "mm" | "percent" | "degree_(angle)":
            return float(value)
        case "degF":
            return f_to_c(value)
        case "km_h-1":
            return kmh_to_ms(value)
        case "kt":
            return value * MS_PER_KNOT
        case "Pa":
            return value / 100
        case _:
            raise ValueError(f"unsupported NWS unit: {unit_code!r}")


def quantity(block: Json | None) -> float | None:
    """``{"unitCode": ..., "value": ...}`` -> SI float, or None when missing."""
    if not block or block.get("value") is None:
        return None
    return to_si(block["value"], block.get("unitCode", ""))


def utc(text: str | None) -> datetime | None:
    if not text:
        return None
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        raise ValueError(f"timestamp without offset: {text!r}")
    return parsed.astimezone(UTC)


def required_utc(text: str | None) -> datetime:
    parsed = utc(text)
    if parsed is None:
        raise ValueError("missing required timestamp")
    return parsed


def compass_to_degrees(direction: str | None) -> float | None:
    if not direction or direction.upper() not in COMPASS:
        return None
    return COMPASS.index(direction.upper()) * 22.5


def parse_wind_speed(text: str | None) -> float | None:
    """``"6 mph"`` / ``"5 to 10 mph"`` / ``"20 km/h"`` -> m/s of the upper bound."""
    if not text:
        return None
    numbers = [float(n) for n in _SPEED.findall(text)]
    if not numbers:
        return None
    top = max(numbers)
    lowered = text.lower()
    if "km/h" in lowered:
        return kmh_to_ms(top)
    if "kt" in lowered or "knot" in lowered:
        return top * MS_PER_KNOT
    return top * MS_PER_MPH


def zone_id(url: str | None) -> str:
    return (url or "").rstrip("/").rpartition("/")[2]


def parse_point(payload: Json) -> GridPoint:
    p = payload["properties"]
    return GridPoint(
        office=p["gridId"],
        grid_x=int(p["gridX"]),
        grid_y=int(p["gridY"]),
        forecast_zone=zone_id(p.get("forecastZone")),
        county_zone=zone_id(p.get("county")),
        fire_zone=zone_id(p.get("fireWeatherZone")),
        radar=p.get("radarStation") or "",
        time_zone=p.get("timeZone") or "",
    )


OBSERVATION_FIELDS = {
    "temperature_c": "temperature",
    "dewpoint_c": "dewpoint",
    "humidity_pct": "relativeHumidity",
    "wind_speed_ms": "windSpeed",
    "wind_gust_ms": "windGust",
    "wind_dir_deg": "windDirection",
    "pressure_hpa": "barometricPressure",
    "sea_level_pressure_hpa": "seaLevelPressure",
    "visibility_m": "visibility",
    "precip_last_hour_mm": "precipitationLastHour",
}


_PRECIP_GROUP = re.compile(r"^P\d{4}$")
_SLP_GROUP = re.compile(r"^SLP(\d{3}|NO)$")


def routine_dry(raw: str | None) -> bool:
    """A routine METAR from an automated station with a precipitation sensor, and no rain.

    A routine report carries a sea-level pressure group (``SLPnnn`` or ``SLPNO``); a SPECI
    does not. An ``AO2`` station reports ``Prrrr`` in each routine report when any
    precipitation fell in the hour (``P0000`` for a trace), and ``PNO`` when the gauge is
    out. So a routine ``AO2`` report with neither means no precipitation (TASK-0117). The
    five-minute reports have no raw message and say nothing.
    """
    if not raw or " RMK " not in raw:
        return False
    remarks = raw.split(" RMK ", 1)[1].split()
    return (
        any(g in ("AO2", "AO2A") for g in remarks)
        and any(_SLP_GROUP.match(g) for g in remarks)
        and "PNO" not in remarks
        and not any(_PRECIP_GROUP.match(g) for g in remarks)
    )


def parse_observation(payload: Json, station: str) -> Observation:
    p = payload["properties"]
    v = {name: quantity(p.get(key)) for name, key in OBSERVATION_FIELDS.items()}
    if v["precip_last_hour_mm"] is None and routine_dry(p.get("rawMessage")):
        v["precip_last_hour_mm"] = 0.0
    qc = {
        name: str(p[key]["qualityControl"])
        for name, key in OBSERVATION_FIELDS.items()
        if (p.get(key) or {}).get("qualityControl") not in (None, *QC_MISSING)
        and v[name] is not None
    }
    return Observation(
        source=f"nws:{station}",
        station=station,
        observed_at=required_utc(p.get("timestamp")),
        temperature_c=v["temperature_c"],
        dewpoint_c=v["dewpoint_c"],
        humidity_pct=v["humidity_pct"],
        wind_speed_ms=v["wind_speed_ms"],
        wind_gust_ms=v["wind_gust_ms"],
        wind_dir_deg=v["wind_dir_deg"],
        pressure_hpa=v["pressure_hpa"],
        sea_level_pressure_hpa=v["sea_level_pressure_hpa"],
        visibility_m=v["visibility_m"],
        precip_last_hour_mm=v["precip_last_hour_mm"],
        description=p.get("textDescription") or None,
        qc=qc,
    )


def period_temperature(period: Json) -> float | None:
    value = period.get("temperature")
    if isinstance(value, Mapping):
        return quantity(value)
    if value is None:
        return None
    return f_to_c(value) if period.get("temperatureUnit", "F") == "F" else float(value)


def parse_forecast(payload: Json, source: str) -> list[ForecastPeriod]:
    props = payload["properties"]
    issued = utc(props.get("updateTime") or props.get("generatedAt"))
    return [
        ForecastPeriod(
            source=source,
            issued_at=issued,
            start=required_utc(period.get("startTime")),
            end=required_utc(period.get("endTime")),
            name=period.get("name") or "",
            is_daytime=bool(period.get("isDaytime")),
            temperature_c=period_temperature(period),
            dewpoint_c=quantity(period.get("dewpoint")),
            humidity_pct=quantity(period.get("relativeHumidity")),
            precip_probability_pct=quantity(period.get("probabilityOfPrecipitation")),
            wind_speed_ms=parse_wind_speed(period.get("windSpeed")),
            wind_dir_deg=compass_to_degrees(period.get("windDirection")),
            short_forecast=period.get("shortForecast") or "",
            detailed_forecast=period.get("detailedForecast") or "",
        )
        for period in props.get("periods", [])
    ]


def parse_alerts(payload: Json) -> list[Alert]:
    alerts = []
    for feature in payload.get("features", []):
        p = feature["properties"]
        alerts.append(
            Alert(
                id=p.get("id") or feature.get("id") or "",
                source="nws:alerts",
                event=p.get("event") or "",
                status=p.get("status") or "",
                message_type=p.get("messageType") or "",
                severity=p.get("severity") or "Unknown",
                urgency=p.get("urgency") or "Unknown",
                certainty=p.get("certainty") or "Unknown",
                headline=p.get("headline"),
                description=p.get("description"),
                instruction=p.get("instruction"),
                area=p.get("areaDesc") or "",
                zones=tuple(zone_id(z) for z in p.get("affectedZones", [])),
                sent=utc(p.get("sent")),
                effective=utc(p.get("effective")),
                onset=utc(p.get("onset")),
                expires=utc(p.get("expires")),
                ends=utc(p.get("ends")),
                references=tuple(
                    r["identifier"] for r in p.get("references") or () if r.get("identifier")
                ),
            )
        )
    return alerts
