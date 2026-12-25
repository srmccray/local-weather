"""US-0017 scenario: the hero's today block, rendered into now.json."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from pytest_bdd import given, scenarios, then, when

from ingestion.read_models import ReadModelInputs, render
from observations.aggregate import (
    ObservationKey,
    ObservationRecord,
    ObservationValues,
    StoredObservation,
)

scenarios("now_summary.feature")

ZONE = ZoneInfo("America/Los_Angeles")
#: 03:30 PST on 2026-12-25; local midnight was 08:00 UTC.
NOW = datetime(2026, 12, 25, 11, 30, tzinfo=UTC)


def reading(at: datetime, temp: float, pressure: float, precip: float | None) -> StoredObservation:
    key = ObservationKey("nws:K0S9", "K0S9", at)
    values = ObservationValues(
        temperature_c=temp, sea_level_pressure_hpa=pressure, precip_last_hour_mm=precip
    )
    return StoredObservation(ObservationRecord(key, values, at), 1)


@given(
    "hourly observations across local midnight with a 3-hour pressure fall of 2.4 hPa",
    target_fixture="rows",
)
def rows() -> list[StoredObservation]:
    start = datetime(2026, 12, 25, 4, 30, tzinfo=UTC)  # 20:30 PST the evening before
    out = []
    for h in range(8):
        at = start + timedelta(hours=h)
        # Before midnight: warmer (12 °C) and wetter; after: 4..7 °C.
        temp = 12.0 if at < datetime(2026, 12, 25, 8, tzinfo=UTC) else 4.0 + (h % 4)
        out.append(reading(at, temp, 1012.0 - 0.8 * h, 1.0 if at.hour < 8 else 0.5))
    return out


@when("the read models are rendered", target_fixture="now")
def rendered(rows: list[StoredObservation]) -> dict[str, Any]:
    files = render(ReadModelInputs(history={"K0S9": rows}, vintage=None), NOW, ZONE)
    return dict(json.loads(files["now.json"]))


@then(
    "`now.json` today has the post-midnight high and low, the summed precipitation, "
    "and pressure_trend `falling`"
)
def check(now: dict[str, Any]) -> None:
    today = now["today"]
    assert now["primary"] == "K0S9" and now["station_names"]["K0S9"] == "Port Townsend"
    # Post-midnight readings are 08:30, 09:30, 10:30 and 11:30 UTC (h = 4..7 -> 4..7 °C).
    assert (today["low_c"], today["high_c"]) == (4.0, 7.0)
    assert today["precip_mm"] == 2.0
    assert today["pressure_tendency_hpa"] == -2.4 and today["pressure_trend"] == "falling"
