"""One row per local day from every history source, by a fixed preference (TASK-0025). Pure.

Temperature and gust come from our own rollups, else ERA5 (modelled), else Coupeville
(observed until 2020). Rain comes from the Greenbank CoCoRaHS gauge first, then the
rollups, ERA5 and Coupeville. Every value says where it came from.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from datetime import date, timedelta
from typing import Any

from almanac.history import DailyNormal, DailyRecord
from almanac.rollups import degree_days

NWS_OBSERVED = "nws-observed"
ERA5 = "era5"
COCORAHS = "cocorahs-greenbank"
COUPEVILLE = "acis-coupeville"
TEMPERATURE_ORDER = (NWS_OBSERVED, ERA5, COUPEVILLE)
RAIN_ORDER = (COCORAHS, NWS_OBSERVED, ERA5, COUPEVILLE)
MAX_DAYS = 400


def _first(
    records: Mapping[str, DailyRecord], order: Sequence[str], field: str
) -> DailyRecord | None:
    for source in order:
        record = records.get(source)
        if record is not None and getattr(record, field) is not None:
            return record
    return None


def _label(record: DailyRecord | None) -> dict[str, str] | None:
    if record is None:
        return None
    return {"source": record.source, "station": record.station, "kind": record.kind}


def day_doc(
    day: date, records: Iterable[DailyRecord], normal: DailyNormal | None
) -> dict[str, Any]:
    by_source = {r.source: r for r in records if r.day == day}
    temp = _first(by_source, TEMPERATURE_ORDER, "tmax_c")
    rain = _first(by_source, RAIN_ORDER, "precip_mm")
    tmax = temp.tmax_c if temp else None
    tmin = temp.tmin_c if temp else None
    hdd, cdd = degree_days(tmax, tmin)
    n_max = normal.tmax_c if normal else None
    n_min = normal.tmin_c if normal else None
    anomaly = None
    if None not in (tmax, tmin, n_max, n_min):
        anomaly = round((tmax + tmin) / 2 - (n_max + n_min) / 2, 2)  # type: ignore[operator]
    return {
        "date": day,
        "tmax_c": tmax,
        "tmin_c": tmin,
        "tmean_c": temp.tmean_c if temp else None,
        "precip_mm": rain.precip_mm if rain else None,
        "gust_ms": temp.wind_max_ms if temp else None,
        "hdd": hdd,
        "cdd": cdd,
        "normal_tmax_c": n_max,
        "normal_tmin_c": n_min,
        "normal_precip_mm": normal.precip_mm if normal else None,
        "anomaly_c": anomaly,
        "sources": {"temperature": _label(temp), "precip": _label(rain)},
    }


def days_doc(
    start: date,
    end: date,
    records: Sequence[DailyRecord],
    normals: Mapping[tuple[int, int], DailyNormal],
) -> list[dict[str, Any]]:
    """Every day in ``[start, end]``, oldest first, with nulls where no source has it."""
    if end < start:
        return []
    by_day: dict[date, list[DailyRecord]] = {}
    for r in records:
        by_day.setdefault(r.day, []).append(r)
    out = []
    day = start
    while day <= end:
        normal = normals.get((day.month, day.day))
        out.append(day_doc(day, by_day.get(day, ()), normal))
        day += timedelta(days=1)
    return out
