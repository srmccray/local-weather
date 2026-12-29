"""TASK-0044 scenarios: the collect job's EMF line, through the entrypoint and collector."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from importlib.resources import files
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from pytest_bdd import given, scenarios, then, when

from almanac.tides import join_levels, parse_extremes, parse_series
from forecasts import marine
from forecasts.open_meteo import split_models
from forecasts.vintages import nws_vintage
from ingestion.collector import STATIONS
from ingestion.run_metrics import NAMESPACE, emf_document
from observations.aqi import parse_open_meteo
from providers.open_meteo import MODELS
from providers.swpc_normalize import parse_kp_forecast
from tests.test_collector_bdd import run
from tests.test_collector_bdd import world as make_world
from tests.test_lambda_entrypoint_bdd import load_handler

scenarios("collector_metrics.feature")

FIXTURE = files("providers") / "fixtures" / "nws" / "gridpoints.json"
#: Every alert in the recorded multi-zone feed is new on the first run (TASK-0013).
ALERTS = len(
    json.loads((files("providers") / "fixtures" / "nws" / "alerts_active.json").read_text())[
        "features"
    ]
)
OPEN_METEO_FIXTURE = files("providers") / "fixtures" / "open_meteo" / "forecast.json"
#: Every recorded Greenbank extreme, and every Port Townsend point with both an observation
#: and a prediction, is new on the first run (TASK-0014).
COOPS = files("providers") / "fixtures" / "coops"
TIDES = len(parse_extremes(json.loads((COOPS / "hilo_9447883.json").read_text()))) + len(
    join_levels(
        parse_series(json.loads((COOPS / "water_level_9444900.json").read_text()), "data"),
        parse_series(json.loads((COOPS / "predictions_9444900.json").read_text()), "predictions"),
    )
)
#: Every CAMS hour gives overall, PM2.5 and PM10 rows; AirNow needs a key (TASK-0015).
AIR = len(
    parse_open_meteo(
        json.loads(
            (files("providers") / "fixtures" / "open_meteo" / "air_quality.json").read_text()
        )
    )
)
NWS_FIXTURES = files("providers") / "fixtures" / "nws"
#: Both marine zones' periods and every recorded Open-Meteo Marine hour (TASK-0024).
MARINE = sum(
    len(
        marine.parse_zone(
            z,
            json.loads((files("providers") / "fixtures" / "nws" / f"marine_{z}.json").read_text()),
        )
    )
    for z in marine.ZONES
) + len(
    marine.parse_open_meteo(
        json.loads((files("providers") / "fixtures" / "open_meteo" / "marine.json").read_text())
    )
)
#: Every recorded SWPC Kp period (TASK-0122).
KP = len(
    parse_kp_forecast(
        json.loads((files("providers") / "fixtures" / "swpc" / "kp_forecast.json").read_text())
    )
)
NOW = datetime.now(UTC)
#: Every hour of the fixtures' first NWS vintage and of the four Open-Meteo vintages.
FORECAST_HOURS = len(nws_vintage(json.loads(FIXTURE.read_text())["properties"], NOW).hours) + sum(
    len(v.hours) for v in split_models(json.loads(OPEN_METEO_FIXTURE.read_text()), MODELS, NOW, NOW)
)


@given("the Lambda handler loaded with a migrated database", target_fixture="module")
def handler_module(monkeypatch: pytest.MonkeyPatch, database_url: str) -> ModuleType:
    return load_handler(monkeypatch, database_url)


@given("a migrated database and an empty archive", target_fixture="world")
def world(database_url: str, tmp_path: Path) -> dict[str, Any]:
    return make_world(database_url, tmp_path)


@when("the collector runs at 05:00 UTC while every station times out")
def all_down(world: dict[str, Any]) -> None:
    run(world, "05:00", failing=STATIONS)


@when("the scheduler invokes the collect job and its log line is captured", target_fixture="emf")
def captured(module: Any, capsys: pytest.CaptureFixture[str]) -> dict[str, Any]:
    module.handler({"job": "collect"}, None)
    lines = [line for line in capsys.readouterr().out.splitlines() if '"_aws"' in line]
    assert len(lines) == 1, lines
    return dict(json.loads(lines[0]))


@then("the EMF line reports CollectorRunOk 1, rows written, and an observation age")
def check_healthy(emf: dict[str, Any]) -> None:
    [directive] = emf["_aws"]["CloudWatchMetrics"]
    assert directive["Namespace"] == NAMESPACE and directive["Dimensions"] == [["FunctionName"]]
    names = {m["Name"] for m in directive["Metrics"]}
    assert names == {"CollectorRunOk", "RowsWritten", "NewestObservationAgeSeconds"}
    # 30 new observations plus every hour of the fixtures' first forecast vintages.
    assert (
        emf["CollectorRunOk"] == 1
        and emf["RowsWritten"] == 30 + FORECAST_HOURS + ALERTS + TIDES + AIR + MARINE + KP
    )
    assert emf["NewestObservationAgeSeconds"] >= 0 and emf["FunctionName"] == "local"


@then("its metrics report CollectorRunOk 0 and no observation age")
def check_failed(world: dict[str, Any]) -> None:
    [summary] = world["runs"]
    document = emf_document(
        function_name="local-weather-api",
        ok=summary.ok,
        rows_written=summary.rows_written,
        newest_observed_at=summary.newest_observed_at,
        now=summary.started_at,
    )
    observed = [o for o in summary.outcomes if o.source == "nws-observations"]
    assert [o.status for o in observed] == ["failed"] and observed[0].inserted == 0
    assert (
        document["CollectorRunOk"] == 0
        and document["RowsWritten"] == FORECAST_HOURS + ALERTS + TIDES + AIR + MARINE + KP
    )
    assert "NewestObservationAgeSeconds" not in document
    names = [m["Name"] for m in document["_aws"]["CloudWatchMetrics"][0]["Metrics"]]
    assert names == ["CollectorRunOk", "RowsWritten"]
