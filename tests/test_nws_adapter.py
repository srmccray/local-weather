"""Adapter behaviour through its public entry points (fixture mode, no network)."""

from __future__ import annotations

import asyncio

import httpx
import pytest

from core.location import GREENBANK_NWS, TOWN_LAT, TOWN_LON
from core.settings import Settings
from providers.nws import USER_AGENT, FixtureTransport, build_nws_adapter

SETTINGS = Settings(provider_mode="fixtures", _env_file=None)


def test_points_resolve_to_the_configured_greenbank_grid() -> None:
    async def go() -> None:
        async with build_nws_adapter(SETTINGS) as adapter:
            point = await adapter.point(TOWN_LAT, TOWN_LON)
        assert (point.office, point.grid_x, point.grid_y) == (
            GREENBANK_NWS.office,
            GREENBANK_NWS.grid_x,
            GREENBANK_NWS.grid_y,
        )
        assert (point.forecast_zone, point.county_zone, point.fire_zone, point.radar) == (
            "WAZ333",
            "WAC029",
            "WAZ653",
            "KATX",
        )

    asyncio.run(go())


def test_repeat_fetch_revalidates_with_if_modified_since() -> None:
    transport = FixtureTransport()

    async def go() -> None:
        async with build_nws_adapter(SETTINGS, transport=transport) as adapter:
            first = await adapter.latest_observation("KNUW")
            second = await adapter.latest_observation("KNUW")
        assert first == second
        assert first.wind_speed_ms is not None and first.temperature_c == 7.2

    asyncio.run(go())
    assert [status for _, status in transport.log] == [200, 304]


def test_daily_forecast_and_empty_alert_zone() -> None:
    async def go() -> None:
        async with build_nws_adapter(SETTINGS) as adapter:
            daily = await adapter.daily_forecast()
            quiet = await adapter.active_alerts("PZZ133")
        assert daily and daily[0].source == "nws:SEW/121,92:daily"
        assert daily[0].name
        assert quiet == []

    asyncio.run(go())


def test_unknown_station_is_an_http_error() -> None:
    async def go() -> None:
        async with build_nws_adapter(SETTINGS) as adapter:
            await adapter.latest_observation("NOPE")

    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(go())


def test_live_mode_targets_weather_gov_with_a_descriptive_user_agent() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"type": "FeatureCollection", "features": []})

    async def go() -> None:
        live = Settings(provider_mode="live", _env_file=None)
        async with build_nws_adapter(live, transport=httpx.MockTransport(handler)) as adapter:
            assert await adapter.active_alerts("WAZ333") == []

    asyncio.run(go())
    assert str(seen[0].url) == "https://api.weather.gov/alerts/active?zone=WAZ333"
    assert seen[0].headers["User-Agent"] == USER_AGENT
    assert "github.com" in USER_AGENT
