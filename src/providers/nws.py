"""httpx NWS adapter (ADR-0020) implementing the provider ports.

Live mode calls https://api.weather.gov with a descriptive User-Agent and
If-Modified-Since revalidation. Fixture mode replays recorded payloads from
``providers/fixtures/nws`` through :class:`FixtureTransport` on a loopback base URL,
so ``core.outbound`` also proves no request can leave the machine.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from importlib.resources import files
from typing import Any, Self

import httpx

from core.location import GREENBANK_NWS, NwsArea
from core.outbound import assert_outbound_allowed
from core.settings import Settings
from providers import nws_normalize as normalize
from providers.models import Alert, ForecastPeriod, GridPoint, Observation
from providers.retry import retrying

LIVE_BASE_URL = "https://api.weather.gov"
FIXTURE_BASE_URL = "http://localhost/nws"
USER_AGENT = "local-weather/0.1 (+https://github.com/srmccray/local-weather)"
FIXTURE_LAST_MODIFIED = "Thu, 24 Dec 2026 23:15:00 GMT"
EMPTY_ALERTS: dict[str, Any] = {"type": "FeatureCollection", "features": []}


class FixtureTransport(httpx.AsyncBaseTransport):
    """Serve recorded NWS JSON by path. ``log`` records ``(path, status)`` per request."""

    def __init__(self) -> None:
        self.root = files("providers") / "fixtures" / "nws"
        self.log: list[tuple[str, int]] = []

    def fixture_name(self, request: httpx.Request) -> str | None:
        parts = request.url.path.removeprefix("/nws/").split("/")
        match parts:
            case ["points", _]:
                return "points.json"
            case ["stations", station, "observations", "latest"]:
                return f"observation_{station}.json"
            case ["stations", station, "observations"]:
                return f"observations_{station}.json"
            case ["gridpoints", _, _]:
                return "gridpoints.json"
            case ["gridpoints", _, _, "forecast"]:
                return "forecast.json"
            case ["gridpoints", _, _, "forecast", "hourly"]:
                return "forecast_hourly.json"
            case ["zones", "forecast", zone, "forecast"]:
                return f"marine_{zone}.json"
            case ["alerts", "active"]:
                zone = request.url.params.get("zone", "")
                # The collector asks for every Greenbank zone at once (TASK-0013).
                return "alerts_active.json" if "," in zone else f"alerts_{zone}.json"
        return None

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        name = self.fixture_name(request)
        resource = self.root / name if name else None
        if resource is not None and resource.is_file():
            status = (
                304 if request.headers.get("If-Modified-Since") == FIXTURE_LAST_MODIFIED else 200
            )
            body = b"" if status == 304 else resource.read_bytes()
        elif name and name.startswith("alerts_"):
            status, body = 200, json.dumps(EMPTY_ALERTS).encode()
        else:
            status, body = 404, b'{"title": "Not Found"}'
        self.log.append((request.url.path, status))
        headers = {"Content-Type": "application/geo+json", "Last-Modified": FIXTURE_LAST_MODIFIED}
        return httpx.Response(status, headers=headers, content=body, request=request)


@dataclass
class NwsAdapter:
    """ObservationSource, ForecastSource and AlertSource over the NWS API."""

    client: httpx.AsyncClient
    provider_mode: str
    area: NwsArea = GREENBANK_NWS
    cache: dict[str, tuple[str, Any]] = field(default_factory=dict)

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.client.aclose()

    async def get_json(
        self, path: str, params: dict[str, str] | None = None, accept: str | None = None
    ) -> Any:
        request = self.client.build_request("GET", path, params=params)
        if accept:
            request.headers["Accept"] = accept
        assert_outbound_allowed(self.provider_mode, str(request.url))
        key = str(request.url)
        if key in self.cache:
            request.headers["If-Modified-Since"] = self.cache[key][0]
        response = await self.client.send(request)
        if response.status_code == 304 and key in self.cache:
            return self.cache[key][1]
        response.raise_for_status()
        payload = response.json()
        if last_modified := response.headers.get("Last-Modified"):
            self.cache[key] = (last_modified, payload)
        return payload

    @property
    def grid_path(self) -> str:
        return f"/gridpoints/{self.area.office}/{self.area.grid_x},{self.area.grid_y}"

    @property
    def grid_source(self) -> str:
        return f"nws:{self.area.office}/{self.area.grid_x},{self.area.grid_y}"

    async def point(self, latitude: float, longitude: float) -> GridPoint:
        """Resolve the grid for a coordinate; callers pass the coarse public location."""
        return normalize.parse_point(await self.get_json(f"/points/{latitude},{longitude}"))

    async def latest_observation(self, station: str) -> Observation:
        payload = await self.get_json(f"/stations/{station}/observations/latest")
        return normalize.parse_observation(payload, station)

    async def observations(self, station: str, start: datetime) -> list[Observation]:
        """Every report since ``start`` (NWS publishes late, so callers re-request a window)."""
        payload = await self.get_json(
            f"/stations/{station}/observations",
            {"start": start.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")},
        )
        return [
            normalize.parse_observation(feature, station)
            for feature in payload.get("features", [])
            if (feature.get("properties") or {}).get("timestamp")
        ]

    async def gridpoint(self) -> dict[str, Any]:
        """The raw gridpoint (every forecast layer plus ``updateTime``) for forecast vintages."""
        payload = await self.get_json(self.grid_path)
        return dict(payload.get("properties") or {})

    async def hourly_forecast(self) -> list[ForecastPeriod]:
        payload = await self.get_json(f"{self.grid_path}/forecast/hourly")
        return normalize.parse_forecast(payload, f"{self.grid_source}:hourly")

    async def daily_forecast(self) -> list[ForecastPeriod]:
        payload = await self.get_json(f"{self.grid_path}/forecast")
        return normalize.parse_forecast(payload, f"{self.grid_source}:daily")

    async def marine_forecast(self, zone: str) -> dict[str, Any]:
        """A marine zone's text forecast (TASK-0024). JSON-LD, about a fifth of the GeoJSON
        size: the zone polygon comes as WKT instead of coordinate pairs."""
        return dict(
            await self.get_json(f"/zones/forecast/{zone}/forecast", accept="application/ld+json")
        )

    async def active_alerts(self, zone: str | tuple[str, ...]) -> list[Alert]:
        """Active alerts for one zone, or the union for several in one request."""
        zones = zone if isinstance(zone, str) else ",".join(zone)
        return normalize.parse_alerts(await self.get_json("/alerts/active", {"zone": zones}))


def build_nws_adapter(
    settings: Settings, transport: httpx.AsyncBaseTransport | None = None
) -> NwsAdapter:
    """Composition entry point: fixture replay in ``fixtures`` mode, live HTTPS otherwise."""
    fixtures = settings.provider_mode == "fixtures"
    client = httpx.AsyncClient(
        base_url=FIXTURE_BASE_URL if fixtures else LIVE_BASE_URL,
        transport=retrying(
            transport or (FixtureTransport() if fixtures else None), fixtures=fixtures
        ),
        headers={"User-Agent": USER_AGENT, "Accept": "application/geo+json"},
        timeout=httpx.Timeout(10.0, connect=5.0),
    )
    return NwsAdapter(client=client, provider_mode=settings.provider_mode)
