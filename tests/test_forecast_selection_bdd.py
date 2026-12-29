"""US-0118 scenarios: the verify job chooses the forecast source per variable."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from forecasts.store import ForecastStore
from forecasts.vintages import ForecastHour, Vintage
from observations.store import ObservationStore
from tests.test_verification_bdd import NOW, job_world, observed_c, run_db, run_verify_job, seed

scenarios("forecast_selection.feature")

NWS = ("nws", "gridpoint")
ECMWF = ("open-meteo", "ecmwf_ifs025")
HRRR = ("open-meteo", "gfs_hrrr")
GEM = ("open-meteo", "gem_hrdps_continental")
BEST_MATCH = ("open-meteo", "best_match")
NAMES = {"NWS": NWS, "ECMWF": ECMWF, "HRRR": HRRR, "GEM": GEM, "best_match": BEST_MATCH}


def scored(
    model: tuple[str, str],
    days: int,
    error: float,
    pop: Callable[[datetime], float | None] = lambda hour: None,
    fresh_hours_ago: int = 1,
) -> list[Vintage]:
    """Vintages every 6 h over ``days`` days, each with a 24 h hour ``error`` °C off, and a
    newest vintage issued ``fresh_hours_ago`` that covers the next 60 hours."""

    def hour(at: datetime) -> ForecastHour:
        return ForecastHour(
            at, temperature_c=observed_c(at) + error, precip_probability_pct=pop(at)
        )

    start = NOW - timedelta(days=days + 1)
    issues = [start + timedelta(hours=6 * i) for i in range(days * 4)]
    past = [Vintage(*model, t, t, (hour(t + timedelta(hours=24)),)) for t in issues]
    newest = NOW - timedelta(hours=fresh_hours_ago)
    ahead = tuple(hour(newest + timedelta(hours=h)) for h in range(1, 61))
    return [*past, Vintage(*model, newest, newest, ahead)]


def add(world: dict[str, Any], vintages: list[Vintage]) -> None:
    async def work(store: ObservationStore) -> None:
        forecasts = ForecastStore(store.engine)
        for v in vintages:
            await forecasts.append(v)

    run_db(world["db"], work)


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch, database_url: str, tmp_path: Path) -> dict[str, Any]:
    return job_world(monkeypatch, database_url, tmp_path)


@given(parsers.parse("{days:d} days of scores where ECMWF beats NWS on temperature by 0.4 °C"))
def ecmwf_wins(world: dict[str, Any], days: int) -> None:
    seed(world["db"], days + 2, [*scored(NWS, days, 1.0), *scored(ECMWF, days, 0.6)])
    world["days"] = days


@given("HRRR is added, 0.1 °C better than ECMWF")
def hrrr_slightly_better(world: dict[str, Any]) -> None:
    add(world, scored(HRRR, world["days"], 0.5))


@given("GEM is added, 0.4 °C better than ECMWF")
def gem_better(world: dict[str, Any]) -> None:
    add(world, scored(GEM, world["days"], 0.2))


@given("16 days of scores where Open-Meteo best_match is best on temperature")
def best_match_best(world: dict[str, Any]) -> None:
    seed(world["db"], 18, [*scored(NWS, 16, 1.0), *scored(BEST_MATCH, 16, 0.1)])


@given(
    "16 days of scores where ECMWF beats NWS on temperature but its newest forecast is 20 hours old"
)
def ecmwf_stale(world: dict[str, Any]) -> None:
    seed(
        world["db"],
        18,
        [*scored(NWS, 16, 1.0), *scored(ECMWF, 16, 0.6, fresh_hours_ago=20)],
    )


def rainy(hour: datetime) -> float:
    """1 mm on every third day. Keyed on the day, not the hour: the 6-hourly issues fall on
    NOW's hour plus 0, 6, 12 and 18, and in an odd UTC hour those are all odd hours, where
    an hour-keyed pattern only ever has traces."""
    return 1.0 if hour.toordinal() % 3 == 0 else 0.0


def knows_rain(hour: datetime) -> float:
    return 80.0 if rainy(hour) >= 0.25 else 10.0


@given("16 days of scores where ECMWF wins on temperature and NWS on rain chance")
def split(world: dict[str, Any]) -> None:
    seed(
        world["db"],
        18,
        [*scored(NWS, 16, 1.0, knows_rain), *scored(ECMWF, 16, 0.6, lambda hour: 50.0)],
        rainy,
    )


@when("the verify job runs")
def verify(world: dict[str, Any]) -> None:
    run_verify_job(world)


def chosen(world: dict[str, Any], variable: str) -> dict[str, Any]:
    [entry] = [s for s in world["doc"]["selection"] if s["variable"] == variable]
    # The owner route and the read model agree.
    assert world["api"].json()["selection"] == world["doc"]["selection"]
    return entry


def model_of(entry: dict[str, Any]) -> tuple[str, str]:
    return (entry["source"], entry["model"])


@then("NWS is used for temperature because fewer than 14 days are scored")
def nws_fallback(world: dict[str, Any]) -> None:
    entry = chosen(world, "temperature")
    days = world["doc"]["window"]["days_with_pairs"]
    assert 8 <= days < 14
    assert model_of(entry) == NWS
    assert (entry["reason"], entry["fallback"], entry["bias_c"]) == (
        f"{days} of 14 days scored",
        True,
        0.0,
    )


@then(parsers.parse("{name} is selected for temperature with a bias of {bias:g} °C"))
def selected_with_bias(world: dict[str, Any], name: str, bias: float) -> None:
    entry = chosen(world, "temperature")
    assert model_of(entry) == NAMES[name]
    assert (entry["bias_c"], entry["fallback"]) == (bias, False)
    assert entry["reason"] == "best over the last 90 days"


@then("ECMWF is still selected for temperature")
def still_ecmwf(world: dict[str, Any]) -> None:
    assert model_of(chosen(world, "temperature")) == ECMWF


@then("best_match is not selected for temperature")
def not_best_match(world: dict[str, Any]) -> None:
    assert model_of(chosen(world, "temperature")) == NWS


@then("NWS is selected for temperature on its own scores")
def nws_on_merit(world: dict[str, Any]) -> None:
    entry = chosen(world, "temperature")
    assert model_of(entry) == NWS
    assert (entry["fallback"], entry["bias_c"]) == (False, 1.0)


@then("ECMWF is selected for temperature and NWS for rain chance")
def per_variable(world: dict[str, Any]) -> None:
    assert model_of(chosen(world, "temperature")) == ECMWF
    rain = chosen(world, "rain_chance")
    assert (model_of(rain), rain["bias_c"], rain["fallback"]) == (NWS, 0.0, False)
