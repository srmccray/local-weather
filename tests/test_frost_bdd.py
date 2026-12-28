"""US-0081 scenarios: frost risk tonight through the read-model publish (TASK-0081)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from pytest_bdd import given, parsers, scenarios, then, when

from forecasts.vintages import ForecastHour, Vintage
from ingestion.read_models import ReadModelInputs, render

scenarios("frost.feature")

ZONE = ZoneInfo("America/Los_Angeles")
NOW = datetime(2026, 12, 26, 2, 0, tzinfo=UTC)  # 18:00 local, Christmas evening
FIRST_FROST = NOW + timedelta(hours=8)  # 02:00 local


def f_to_c(f: float) -> float:
    return (f - 32) * 5 / 9


def night(cold_c: float, sky: float, wind: float, dew: float) -> ReadModelInputs:
    hours = []
    for i in range(30):
        t = NOW + timedelta(hours=i)
        cold = FIRST_FROST <= t < FIRST_FROST + timedelta(hours=5)
        hours.append(
            ForecastHour(
                t,
                temperature_c=cold_c if cold else 6.0,
                dewpoint_c=dew,
                wind_speed_ms=wind,
                sky_cover_pct=sky,
                precip_probability_pct=5.0,
                precip_mm=0.0,
            )
        )
    vintage = Vintage("open-meteo", "best_match", NOW - timedelta(hours=1), NOW, tuple(hours))
    return ReadModelInputs(history={}, vintage=vintage)


@given(
    parsers.parse("a forecast night with a 30°F low, 10% sky cover and 1 m/s wind"),
    target_fixture="inputs",
)
def clear_calm() -> ReadModelInputs:
    return night(f_to_c(30), 10.0, 1.0, -3.0)


@given("a cloudy forecast night with a 33°F low", target_fixture="inputs")
def cloudy() -> ReadModelInputs:
    return night(f_to_c(33), 90.0, 1.0, 0.2)


@given("a forecast night falling to 26°F under cloud", target_fixture="inputs")
def hard() -> ReadModelInputs:
    return night(f_to_c(26), 95.0, 4.0, -5.0)


@when("the read models are published", target_fixture="now")
def publish(inputs: ReadModelInputs) -> dict[str, Any]:
    now: dict[str, Any] = json.loads(render(inputs, NOW, ZONE)["now.json"])
    return now


def clause(now: dict[str, Any], kind: str) -> dict[str, Any] | None:
    return next((c for c in now["summary"]["clauses"] if c["kind"] == kind), None)


@then("the summary has a light frost clause at the first frost hour")
def light(now: dict[str, Any]) -> None:
    c = clause(now, "frost")
    assert c is not None and c["value"] == "light"
    assert datetime.fromisoformat(c["at"]) == FIRST_FROST
    assert c["detail"] == {"level": "light", "low_c": -1.1, "clear_calm": True, "white": True}
    assert clause(now, "freeze") is None


@then("now.json says the night is clear and calm with a white frost")
def block(now: dict[str, Any]) -> None:
    f = now["frost"]
    assert (f["level"], f["clear_calm"], f["white"]) == ("light", True, True)
    assert datetime.fromisoformat(f["start"]) == FIRST_FROST
    assert datetime.fromisoformat(f["night_start"]) == NOW
    assert datetime.fromisoformat(f["night_end"]) == NOW + timedelta(hours=16)


@then("there is no frost clause and no freeze clause")
def none(now: dict[str, Any]) -> None:
    assert clause(now, "frost") is None and clause(now, "freeze") is None
    assert all("detail" not in c for c in now["summary"]["clauses"])


@then("now.json's frost level is none")
def level_none(now: dict[str, Any]) -> None:
    assert now["frost"]["level"] == "none" and now["frost"]["start"] is None
    assert now["frost"]["low_c"] == 0.6


@then("the summary has a hard frost clause and no freeze clause")
def hard_clause(now: dict[str, Any]) -> None:
    c = clause(now, "frost")
    assert c is not None and c["value"] == "hard" and c["detail"]["clear_calm"] is False
    assert clause(now, "freeze") is None
