"""US-0009 scenarios through the public adapter factory in fixture mode (ADR-0020)."""

from __future__ import annotations

import asyncio
from datetime import UTC
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from core.outbound import OutboundBlockedError
from core.settings import Settings
from providers.models import Alert, ForecastPeriod, Observation
from providers.nws import FixtureTransport, NwsAdapter, build_nws_adapter

scenarios("nws_adapter.feature")

FIXTURE_SETTINGS = Settings(provider_mode="fixtures", _env_file=None)


def run(coro: Any) -> Any:
    return asyncio.run(coro)


@pytest.fixture
def transport() -> FixtureTransport:
    return FixtureTransport()


@given("the recorded K0S9 latest-observation fixture", target_fixture="adapter")
@given("a fixture where windGust.value is null", target_fixture="adapter")
@given("the fixture-mode NWS adapter", target_fixture="adapter")
def fixture_adapter(transport: FixtureTransport) -> NwsAdapter:
    return build_nws_adapter(FIXTURE_SETTINGS, transport=transport)


async def fetch_latest(adapter: NwsAdapter, station: str) -> Observation:
    async with adapter:
        return await adapter.latest_observation(station)


@when("the fake adapter fetches the latest observation", target_fixture="obs")
@when("the observation is normalized", target_fixture="obs")
def latest(adapter: NwsAdapter) -> Observation:
    return run(fetch_latest(adapter, "K0S9"))


@then(
    parsers.parse(
        'temperature is in degC, wind in m/s, the timestamp is UTC, and the source is "{source}"'
    )
)
def check_obs(obs: Observation, source: str) -> None:
    assert obs.source == source
    assert obs.station == "K0S9"
    assert obs.temperature_c == 8.0
    assert obs.wind_speed_ms == pytest.approx(5.544 / 3.6)
    assert obs.pressure_hpa == pytest.approx(1005.4188)
    assert obs.observed_at.tzinfo is UTC
    assert obs.observed_at.isoformat() == "2026-12-24T21:35:00+00:00"
    assert obs.qc["temperature_c"] == "V"
    assert obs.kind == "observed"


@then("gust is None, never 0")
def check_gust(obs: Observation) -> None:
    assert obs.wind_gust_ms is None
    assert "wind_gust_ms" not in obs.qc


async def fetch_bundle(adapter: NwsAdapter) -> tuple[list[ForecastPeriod], list[Alert]]:
    async with adapter:
        return await adapter.hourly_forecast(), await adapter.active_alerts("WAZ333")


@when("it fetches the hourly forecast and Island County alerts", target_fixture="bundle")
def bundle(adapter: NwsAdapter) -> tuple[list[ForecastPeriod], list[Alert]]:
    return run(fetch_bundle(adapter))


@then("hourly periods are UTC with temperature in degC and wind in m/s")
def check_hourly(bundle: tuple[list[ForecastPeriod], list[Alert]]) -> None:
    hourly = bundle[0]
    assert len(hourly) == 48
    first = hourly[0]
    assert first.source == "nws:SEW/121,92:hourly"
    assert first.start.tzinfo is UTC and first.start.isoformat() == "2026-12-25T00:00:00+00:00"
    assert first.temperature_c == pytest.approx((43 - 32) * 5 / 9)
    assert first.wind_speed_ms == pytest.approx(6 * 0.44704)
    assert first.wind_dir_deg == 157.5
    assert first.precip_probability_pct == 15
    assert all(p.end > p.start for p in hourly)


@then("alerts carry their event, severity and affected zones")
def check_alerts(bundle: tuple[list[ForecastPeriod], list[Alert]]) -> None:
    alerts = bundle[1]
    events = {a.event for a in alerts}
    assert {"Coastal Flood Advisory", "Coastal Flood Watch"} <= events
    assert all("WAZ333" in a.zones for a in alerts)
    assert all(a.severity and a.expires is None or a.expires.tzinfo is UTC for a in alerts)


async def fetch_absolute(adapter: NwsAdapter) -> None:
    async with adapter:
        await adapter.get_json("https://api.weather.gov/alerts/active")


@when("it requests an absolute api.weather.gov URL", target_fixture="outcome")
def absolute(adapter: NwsAdapter, transport: FixtureTransport) -> BaseException | None:
    try:
        run(fetch_absolute(adapter))
    except OutboundBlockedError as error:
        return error
    return None


@then("the request is blocked before leaving the machine")
def check_blocked(outcome: BaseException | None, transport: FixtureTransport) -> None:
    assert isinstance(outcome, OutboundBlockedError)
    assert transport.log == []
