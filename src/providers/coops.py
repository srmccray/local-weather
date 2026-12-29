"""NOAA CO-OPS tides and water levels adapter (TASK-0014).

No API key. Every request names only a public tide station, never a location, and
identifies the client with ``application=local-weather`` as CO-OPS asks.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from importlib.resources import files
from typing import Any, Self

import httpx

from core.outbound import assert_outbound_allowed
from core.settings import Settings
from providers.retry import retrying

LIVE_BASE_URL = "https://api.tidesandcurrents.noaa.gov"
FIXTURE_BASE_URL = "http://localhost/coops"
PATH = "/api/prod/datagetter"
COMMON = {
    "datum": "MLLW",
    "units": "metric",
    "time_zone": "gmt",
    "format": "json",
    "application": "local-weather",
}


def fixture_name(params: httpx.QueryParams) -> str:
    product, station = params.get("product"), params.get("station")
    if product == "predictions" and params.get("interval") == "hilo":
        return f"hilo_{station}.json"
    return f"{product}_{station}.json"


class FixtureTransport(httpx.AsyncBaseTransport):
    """Serve the recorded CO-OPS responses by product and station."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        resource = files("providers") / "fixtures" / "coops" / fixture_name(request.url.params)
        if request.url.path.removeprefix("/coops") != PATH or not resource.is_file():
            body = {"error": {"message": "No data was found."}}
            return httpx.Response(200, json=body, request=request)
        headers = {"Content-Type": "application/json"}
        return httpx.Response(200, headers=headers, content=resource.read_bytes(), request=request)


@dataclass
class CoopsAdapter:
    client: httpx.AsyncClient
    provider_mode: str

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.client.aclose()

    async def _get(self, params: dict[str, str]) -> dict[str, Any]:
        request = self.client.build_request("GET", PATH, params={**params, **COMMON})
        assert_outbound_allowed(self.provider_mode, str(request.url))
        response = await self.client.send(request)
        response.raise_for_status()
        body = dict(response.json())
        # CO-OPS reports a bad station or empty range as 200 with an "error" object.
        if "error" in body:
            raise ValueError(f"CO-OPS: {body['error'].get('message', body['error'])}")
        return body

    async def predictions(
        self, station: str, begin: datetime, hours: int, interval: str
    ) -> dict[str, Any]:
        """Predicted tides: ``interval`` is ``hilo`` (extremes) or ``6`` (minutes)."""
        return await self._get(
            {
                "product": "predictions",
                "station": station,
                "interval": interval,
                "begin_date": begin.strftime("%Y%m%d %H:%M"),
                "range": str(hours),
            }
        )

    async def water_level(self, station: str, hours: int) -> dict[str, Any]:
        """The observed 6-minute water level over the last ``hours``."""
        return await self._get({"product": "water_level", "station": station, "range": str(hours)})


def build_coops_adapter(
    settings: Settings, transport: httpx.AsyncBaseTransport | None = None
) -> CoopsAdapter:
    fixtures = settings.provider_mode == "fixtures"
    client = httpx.AsyncClient(
        base_url=FIXTURE_BASE_URL if fixtures else LIVE_BASE_URL,
        transport=retrying(
            transport or (FixtureTransport() if fixtures else None), fixtures=fixtures
        ),
        headers={"Accept": "application/json"},
        timeout=httpx.Timeout(15.0, connect=5.0),
    )
    return CoopsAdapter(client=client, provider_mode=settings.provider_mode)
