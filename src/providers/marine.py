"""Open-Meteo Marine (TASK-0024): model waves and sea temperature at the town point.

Asked about the town point only (ADR-0021); the API snaps it to the nearest sea cell,
48.125 N 122.542 W in Saratoga Passage. Open-Meteo warns that coastal accuracy is
limited and that it is not for navigation, so the dashboard labels it as a model.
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

LIVE_URL = "https://marine-api.open-meteo.com"
FIXTURE_URL = "http://localhost/open-meteo-marine"
PATH = "/v1/marine"
HOURLY = ("wave_height", "wave_period", "wave_direction", "sea_surface_temperature")


class FixtureTransport(httpx.AsyncBaseTransport):
    """Serve the recorded marine response; ``requests`` keeps every request seen."""

    def __init__(self) -> None:
        self.body = (files("providers") / "fixtures" / "open_meteo" / "marine.json").read_bytes()
        self.requests: list[httpx.Request] = []

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.url.path.removeprefix("/open-meteo-marine") != PATH:
            return httpx.Response(404, json={"reason": "Not Found"}, request=request)
        headers = {"Content-Type": "application/json"}
        return httpx.Response(200, headers=headers, content=self.body, request=request)


@dataclass
class OpenMeteoMarineAdapter:
    client: httpx.AsyncClient
    provider_mode: str

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.client.aclose()

    async def hourly(self) -> dict[str, Any]:
        params = {
            "latitude": f"{TOWN_LAT:.2f}",
            "longitude": f"{TOWN_LON:.2f}",
            "hourly": ",".join(HOURLY),
            "timezone": "GMT",
            "forecast_days": "2",
        }
        request = self.client.build_request("GET", PATH, params=params)
        assert_outbound_allowed(self.provider_mode, str(request.url))
        response = await self.client.send(request)
        response.raise_for_status()
        body = response.json()
        if not isinstance(body, dict) or "hourly" not in body:
            raise ValueError(f"Open-Meteo Marine: unexpected body {str(body)[:200]}")
        return body


def build_open_meteo_marine_adapter(
    settings: Settings, transport: httpx.AsyncBaseTransport | None = None
) -> OpenMeteoMarineAdapter:
    fixtures = settings.provider_mode == "fixtures"
    client = httpx.AsyncClient(
        base_url=FIXTURE_URL if fixtures else LIVE_URL,
        transport=retrying(
            transport or (FixtureTransport() if fixtures else None), fixtures=fixtures
        ),
        headers={"Accept": "application/json"},
        timeout=httpx.Timeout(15.0, connect=5.0),
    )
    return OpenMeteoMarineAdapter(client=client, provider_mode=settings.provider_mode)
