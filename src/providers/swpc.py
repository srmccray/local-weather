"""NOAA Space Weather Prediction Center (TASK-0122): the 3-day planetary Kp forecast.

A public JSON product with no key. The User-Agent is the NWS adapter's, which names the
repo and nothing else.
"""

from __future__ import annotations

from dataclasses import dataclass
from importlib.resources import files
from typing import Any, Self

import httpx

from core.outbound import assert_outbound_allowed
from core.settings import Settings
from providers.nws import USER_AGENT
from providers.retry import retrying

LIVE_URL = "https://services.swpc.noaa.gov"
FIXTURE_URL = "http://localhost/swpc"
PATH = "/products/noaa-planetary-k-index-forecast.json"


class FixtureTransport(httpx.AsyncBaseTransport):
    """Serve the recorded Kp forecast (SPIKE-0121); ``body`` may be replaced by a test."""

    def __init__(self, body: Any = None) -> None:
        recorded = (files("providers") / "fixtures" / "swpc" / "kp_forecast.json").read_bytes()
        self.body: Any = body
        self.recorded = recorded
        self.requests: list[httpx.Request] = []

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.url.path.removeprefix("/swpc") != PATH:
            return httpx.Response(404, json={"reason": "Not Found"}, request=request)
        headers = {"Content-Type": "application/json"}
        if self.body is None:
            return httpx.Response(200, headers=headers, content=self.recorded, request=request)
        return httpx.Response(200, headers=headers, json=self.body, request=request)


@dataclass
class SwpcAdapter:
    client: httpx.AsyncClient
    provider_mode: str

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.client.aclose()

    async def kp_forecast(self) -> Any:
        request = self.client.build_request("GET", PATH)
        assert_outbound_allowed(self.provider_mode, str(request.url))
        response = await self.client.send(request)
        response.raise_for_status()
        body = response.json()
        if not isinstance(body, list):
            raise ValueError(f"SWPC Kp: unexpected body {str(body)[:200]}")
        return body


def build_swpc_adapter(
    settings: Settings, transport: httpx.AsyncBaseTransport | None = None
) -> SwpcAdapter:
    fixtures = settings.provider_mode == "fixtures"
    client = httpx.AsyncClient(
        base_url=FIXTURE_URL if fixtures else LIVE_URL,
        transport=retrying(
            transport or (FixtureTransport() if fixtures else None), fixtures=fixtures
        ),
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
        timeout=httpx.Timeout(15.0, connect=5.0),
    )
    return SwpcAdapter(client=client, provider_mode=settings.provider_mode)
