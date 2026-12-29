"""Air quality adapters (TASK-0015): Open-Meteo CAMS (no key) and AirNow (optional key).

Both are asked about the town point only (ADR-0021). The AirNow key travels as the
``API_KEY`` query parameter, the only way AirNow accepts it, so it must never reach a
log line, an archived URL or a ledgered error: ``redact`` strips it, and httpx's
request logging (which prints full URLs at INFO) is held at WARNING.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from importlib.resources import files
from typing import Any, Self

import httpx

from core.location import TOWN_LAT, TOWN_LON
from core.outbound import assert_outbound_allowed
from core.settings import Settings
from providers.retry import retrying

OPEN_METEO_AIR_URL = "https://air-quality-api.open-meteo.com"
AIRNOW_URL = "https://www.airnowapi.org"
FIXTURE_OPEN_METEO_AIR = "http://localhost/open-meteo-air"
FIXTURE_AIRNOW = "http://localhost/airnow"
OPEN_METEO_PATH = "/v1/air-quality"
#: The replacement for ``aq/observation/latLong/current``, retired 2026-10-01.
AIRNOW_PATH = "/aq/observation/current/ziplatlong/"
HOURLY = ("us_aqi", "pm2_5", "pm10", "us_aqi_pm2_5", "us_aqi_pm10")
KEY_PARAM = re.compile(r"(?i)(api_key=)[^&\s\"']+")

for noisy in ("httpx", "httpcore"):
    logging.getLogger(noisy).setLevel(logging.WARNING)


def redact(text: str, key: str = "") -> str:
    """``text`` with any ``API_KEY=...`` value, and the key itself, replaced."""
    text = KEY_PARAM.sub(r"\1<redacted>", text)
    return text.replace(key, "<redacted>") if key else text


def point() -> dict[str, str]:
    return {"latitude": f"{TOWN_LAT:.2f}", "longitude": f"{TOWN_LON:.2f}"}


class FixtureTransport(httpx.AsyncBaseTransport):
    """Serve the recorded Open-Meteo air-quality and AirNow responses."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path
        if path.endswith(OPEN_METEO_PATH):
            name = ("open_meteo", "air_quality.json")
        elif path.endswith(AIRNOW_PATH):
            name = ("airnow", "current.json")
        else:
            return httpx.Response(404, json={"reason": "Not Found"}, request=request)
        body = (files("providers") / "fixtures" / name[0] / name[1]).read_bytes()
        headers = {"Content-Type": "application/json"}
        return httpx.Response(200, headers=headers, content=body, request=request)


@dataclass
class AirAdapter:
    client: httpx.AsyncClient
    provider_mode: str

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.client.aclose()

    async def _get(self, path: str, params: dict[str, str]) -> Any:
        request = self.client.build_request("GET", path, params=params)
        assert_outbound_allowed(self.provider_mode, str(request.url))
        response = await self.client.send(request)
        response.raise_for_status()
        return response.json()


@dataclass
class OpenMeteoAirAdapter(AirAdapter):
    async def hourly(self) -> dict[str, Any]:
        """Yesterday, today and tomorrow of CAMS US AQI, PM2.5 and PM10 at the town point."""
        params = {
            **point(),
            "hourly": ",".join(HOURLY),
            "timezone": "GMT",
            "past_days": "1",
            "forecast_days": "2",
        }
        return dict(await self._get(OPEN_METEO_PATH, params))


@dataclass
class AirNowAdapter(AirAdapter):
    key: str = ""

    async def current(self) -> list[dict[str, Any]]:
        """The closest monitor's current reading per pollutant within 50 miles."""
        params = {"format": "application/json", **point(), "API_KEY": self.key}
        body = await self._get(AIRNOW_PATH, params)
        if isinstance(body, dict):  # AirNow reports errors as {"WebServiceError": [...]}
            raise ValueError(f"AirNow: {redact(str(body), self.key)}")
        return list(body)


def _client(settings: Settings, live: str, fixture: str, transport: Any) -> httpx.AsyncClient:
    fixtures = settings.provider_mode == "fixtures"
    return httpx.AsyncClient(
        base_url=fixture if fixtures else live,
        transport=retrying(
            transport or (FixtureTransport() if fixtures else None), fixtures=fixtures
        ),
        headers={"Accept": "application/json"},
        timeout=httpx.Timeout(15.0, connect=5.0),
    )


def build_open_meteo_air_adapter(
    settings: Settings, transport: httpx.AsyncBaseTransport | None = None
) -> OpenMeteoAirAdapter:
    client = _client(settings, OPEN_METEO_AIR_URL, FIXTURE_OPEN_METEO_AIR, transport)
    return OpenMeteoAirAdapter(client=client, provider_mode=settings.provider_mode)


def build_airnow_adapter(
    settings: Settings, transport: httpx.AsyncBaseTransport | None = None
) -> AirNowAdapter:
    client = _client(settings, AIRNOW_URL, FIXTURE_AIRNOW, transport)
    return AirNowAdapter(client, settings.provider_mode, settings.airnow_api_key)
