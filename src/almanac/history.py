"""Daily history records and normals (TASK-0016): pure parsing, no I/O.

ERA5 is a reanalysis (``modelled``); ACIS stations are ``observed``. ACIS returns
strings in °F and inches with flags: ``M`` missing, ``T`` trace, ``S`` included in a
later accumulation, and an ``A`` suffix on that accumulated total.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

MODELLED, OBSERVED = "modelled", "observed"
MM_PER_INCH = 25.4


@dataclass(frozen=True)
class DailyRecord:
    source: str
    station: str
    day: date
    kind: str
    tmax_c: float | None = None
    tmin_c: float | None = None
    precip_mm: float | None = None
    snow_mm: float | None = None
    wind_max_ms: float | None = None
    flags: tuple[str, ...] = ()
    #: Our own rollups only (TASK-0025): the hourly mean and how many hours it covers.
    tmean_c: float | None = None
    hours: int | None = None


@dataclass(frozen=True)
class DailyNormal:
    station: str
    month: int
    day: int
    tmax_c: float | None
    tmin_c: float | None
    precip_mm: float | None


def f_to_c(value: float) -> float:
    return round((value - 32) * 5 / 9, 2)


def in_to_mm(value: float) -> float:
    return round(value * MM_PER_INCH, 2)


def acis_value(raw: object) -> tuple[float | None, tuple[str, ...]]:
    """A numeric ACIS value in its own units, and its flags."""
    text = str(raw).strip()
    if text in {"M", "S", ""}:
        return None, ()
    if text == "T":
        return 0.0, ("trace",)
    flags: tuple[str, ...] = ()
    if text.endswith("A"):
        text, flags = text[:-1], ("accumulated",)
    try:
        return float(text), flags
    except ValueError:
        return None, ()


def _temp(raw: object) -> float | None:
    value, _ = acis_value(raw)
    return None if value is None else f_to_c(value)


def _amount(raw: object, name: str) -> tuple[float | None, tuple[str, ...]]:
    value, flags = acis_value(raw)
    if value is None:
        return None, ()
    return max(0.0, in_to_mm(value)), tuple(f"{name}_{f}" for f in flags)


def parse_acis(
    payload: Mapping[str, Any], source: str, station: str, elems: Sequence[str]
) -> list[DailyRecord]:
    """ACIS rows of ``[date, *values]``, valued in the order of ``elems``."""
    out = []
    for row in payload.get("data", ()):
        values = dict(zip(elems, row[1:], strict=False))
        precip, precip_flags = _amount(values.get("pcpn", "M"), "precip")
        snow, snow_flags = _amount(values.get("snow", "M"), "snow")
        out.append(
            DailyRecord(
                source,
                station,
                date.fromisoformat(row[0]),
                OBSERVED,
                tmax_c=_temp(values.get("maxt", "M")),
                tmin_c=_temp(values.get("mint", "M")),
                precip_mm=precip,
                snow_mm=snow,
                flags=precip_flags + snow_flags,
            )
        )
    return out


def era5_station(payload: Mapping[str, Any]) -> str:
    """The grid cell Open-Meteo used, e.g. ``era5:48.25,-122.50``."""
    return f"era5:{float(payload['latitude']):.2f},{float(payload['longitude']):.2f}"


def parse_era5(payload: Mapping[str, Any], source: str = "era5") -> list[DailyRecord]:
    daily = payload.get("daily", {})
    station = era5_station(payload)

    def col(name: str, i: int) -> float | None:
        values = daily.get(name) or ()
        value = values[i] if i < len(values) else None
        return None if value is None else float(value)

    out = []
    for i, stamp in enumerate(daily.get("time", ())):
        snow_cm = col("snowfall_sum", i)
        out.append(
            DailyRecord(
                source,
                station,
                date.fromisoformat(stamp),
                MODELLED,
                tmax_c=col("temperature_2m_max", i),
                tmin_c=col("temperature_2m_min", i),
                precip_mm=col("precipitation_sum", i),
                snow_mm=None if snow_cm is None else round(snow_cm * 10, 2),
                wind_max_ms=col("wind_speed_10m_max", i),
            )
        )
    return out


def parse_normals(payload: Mapping[str, Any], station: str) -> list[DailyNormal]:
    """One normal per month and day of a leap reference year, Feb 29 included."""
    out = []
    for row in payload.get("data", ()):
        day = date.fromisoformat(row[0])
        precip, _ = _amount(row[3] if len(row) > 3 else "M", "precip")
        out.append(DailyNormal(station, day.month, day.day, _temp(row[1]), _temp(row[2]), precip))
    return out


def parse_era5_hourly(payload: Mapping[str, Any]) -> list[tuple[datetime, float]]:
    """``(UTC hour, temperature_c)`` from an ERA5 ``hourly`` payload (``timezone=GMT``); hours
    still inside ERA5's lag come back null and are skipped (TASK-0082)."""
    hourly = payload.get("hourly", {})
    out = []
    for stamp, value in zip(hourly.get("time", []), hourly.get("temperature_2m", []), strict=False):
        if value is not None:
            out.append((datetime.fromisoformat(stamp).replace(tzinfo=UTC), float(value)))
    return out
