"""Open-Meteo multi-model forecast adapter (TASK-0049).

One request returns every model's hourly series, with each column suffixed by its
model. It is always made at the town point: the home never leaves SSM (ADR-0021).
No API key; the free tier is for non-commercial use, which this personal site is.
"""

from __future__ import annotations

from dataclasses import dataclass
from importlib.resources import files
from typing import Any, Self

import httpx

from core.location import TOWN_LAT, TOWN_LON
from core.outbound import assert_outbound_allowed
from core.settings import Settings
from providers.retry import retrying

LIVE_BASE_URL = "https://api.open-meteo.com"
FIXTURE_BASE_URL = "http://localhost/open-meteo"
#: Models compared in forecast verification (PRD-0008); ``best_match`` is the default.
MODELS: tuple[str, ...] = ("best_match", "gfs_hrrr", "ecmwf_ifs025", "gem_hrdps_continental")
#: Native 15-minute CONUS models for the nowcast (ADR-0030 §1); RRFS first, it outlives HRRR.
NOWCAST_MODELS: tuple[str, ...] = ("ncep_rrfs_conus", "gfs_hrrr")
NOWCAST_SLOTS = 8
#: One more than the slots shown: Open-Meteo's first label is the current quarter-hour, whose
#: value covers the 15 minutes already past, so the nowcast drops it (seen on prod 2026-12-28).
NOWCAST_REQUEST = NOWCAST_SLOTS + 1
HOURLY: tuple[str, ...] = (
    "temperature_2m",
    "dew_point_2m",
    "relative_humidity_2m",
    "precipitation",
    "precipitation_probability",
    "wind_speed_10m",
    "wind_gusts_10m",
    "wind_direction_10m",
    "cloud_cover",
    "soil_temperature_6cm",
)


def nowcast_params(latitude: float = TOWN_LAT, longitude: float = TOWN_LON) -> dict[str, str]:
    """The next 2 hours of 15-minute precipitation and snowfall (TASK-0087, ADR-0030)."""
    return {
        "latitude": f"{latitude:.2f}",
        "longitude": f"{longitude:.2f}",
        "minutely_15": "precipitation,snowfall",
        "models": ",".join(NOWCAST_MODELS),
        "timezone": "GMT",
        "forecast_minutely_15": str(NOWCAST_REQUEST),
    }


def forecast_params(latitude: float = TOWN_LAT, longitude: float = TOWN_LON) -> dict[str, str]:
    return {
        "latitude": f"{latitude:.2f}",
        "longitude": f"{longitude:.2f}",
        "hourly": ",".join(HOURLY),
        "models": ",".join(MODELS),
        "wind_speed_unit": "ms",
        "timezone": "GMT",
        "forecast_days": "7",
    }


class FixtureTransport(httpx.AsyncBaseTransport):
    """Serve the recorded multi-model response; ``requests`` keeps every request seen."""

    def __init__(self) -> None:
        folder = files("providers") / "fixtures" / "open_meteo"
        self.body = (folder / "forecast.json").read_bytes()
        #: The recorded 15-minute response (TASK-0087); tests may replace it.
        self.nowcast_body = (folder / "nowcast.json").read_bytes()
        self.requests: list[httpx.Request] = []

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.url.path.removeprefix("/open-meteo") != "/v1/forecast":
            return httpx.Response(404, json={"reason": "Not Found"}, request=request)
        headers = {"Content-Type": "application/json"}
        body = self.nowcast_body if "minutely_15" in request.url.params else self.body
        return httpx.Response(200, headers=headers, content=body, request=request)


@dataclass
class OpenMeteoAdapter:
    client: httpx.AsyncClient
    provider_mode: str

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.client.aclose()

    async def forecast(self) -> dict[str, Any]:
        """The raw multi-model hourly forecast at the town point."""
        request = self.client.build_request("GET", "/v1/forecast", params=forecast_params())
        assert_outbound_allowed(self.provider_mode, str(request.url))
        response = await self.client.send(request)
        response.raise_for_status()
        return dict(response.json())

    async def nowcast(self) -> dict[str, Any]:
        """The raw 15-minute nowcast payload at the town point."""
        request = self.client.build_request("GET", "/v1/forecast", params=nowcast_params())
        assert_outbound_allowed(self.provider_mode, str(request.url))
        response = await self.client.send(request)
        response.raise_for_status()
        return dict(response.json())


def build_open_meteo_adapter(
    settings: Settings, transport: httpx.AsyncBaseTransport | None = None
) -> OpenMeteoAdapter:
    fixtures = settings.provider_mode == "fixtures"
    client = httpx.AsyncClient(
        base_url=FIXTURE_BASE_URL if fixtures else LIVE_BASE_URL,
        transport=retrying(
            transport or (FixtureTransport() if fixtures else None), fixtures=fixtures
        ),
        headers={"Accept": "application/json"},
        timeout=httpx.Timeout(15.0, connect=5.0),
    )
    return OpenMeteoAdapter(client=client, provider_mode=settings.provider_mode)
