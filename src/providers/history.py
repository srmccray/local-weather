"""Long-history adapters (TASK-0016): the Open-Meteo ERA5 archive and ACIS ``StnData``.

ERA5 is asked about the town point only (ADR-0021); ACIS by public station id. Neither
needs a key. Both return raw JSON; ``almanac.history`` parses it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from importlib.resources import files
from typing import Any, Self

import httpx

from core.location import TOWN_LAT, TOWN_LON
from core.outbound import assert_outbound_allowed
from core.settings import Settings
from providers.retry import retrying

ERA5_URL = "https://archive-api.open-meteo.com"
ACIS_URL = "https://data.rcc-acis.org"
FIXTURE_ERA5 = "http://localhost/era5"
FIXTURE_ACIS = "http://localhost/acis"
ERA5_DAILY = (
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "snowfall_sum",
    "wind_speed_10m_max",
)
ERA5_HOURLY = ("temperature_2m", "precipitation", "wind_speed_10m", "pressure_msl")


def _recorded(*parts: str) -> Any:
    return json.loads((files("providers").joinpath("fixtures", *parts)).read_text())


def _days(start: date, end: date) -> list[date]:
    return [start + timedelta(days=i) for i in range((end - start).days + 1)]


class FixtureTransport(httpx.AsyncBaseTransport):
    """Answer any date range from the recorded samples, cycled day by day.

    The recorded responses are short; a backfill spans decades. Each requested day
    takes the recorded day at the same offset modulo the sample's length, so payload
    shapes, units and flags are exactly the recorded ones.
    """

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path
        if path.endswith("/v1/archive"):
            body = self._era5(request.url.params)
        elif path.endswith("/StnData"):
            body = self._acis(json.loads(request.content))
        else:
            return httpx.Response(404, json={"error": "not found"}, request=request)
        return httpx.Response(200, json=body, request=request)

    def _era5(self, params: httpx.QueryParams) -> dict[str, Any]:
        start, end = (
            date.fromisoformat(params["start_date"]),
            date.fromisoformat(params["end_date"]),
        )
        hourly = "hourly" in params
        sample = _recorded("era5", "hourly_1940-01-01.json" if hourly else "daily_1940.json")
        block = sample["hourly" if hourly else "daily"]
        n = len(block["time"])
        if hourly:
            stamps = [
                (datetime.combine(d, datetime.min.time()) + timedelta(hours=h)).isoformat(
                    timespec="minutes"
                )
                for d in _days(start, end)
                for h in range(24)
            ]
        else:
            stamps = [d.isoformat() for d in _days(start, end)]
        out = {k: [block[k][i % n] for i in range(len(stamps))] for k in block if k != "time"}
        return {**sample, ("hourly" if hourly else "daily"): {"time": stamps, **out}}

    def _acis(self, query: dict[str, Any]) -> dict[str, Any]:
        sid = query["sid"]
        if any(isinstance(e, dict) and e.get("normal") for e in query["elems"]):
            return dict(_recorded("acis", "coupeville_normals.json"))
        name = "coupeville_1895.json" if sid == "USC00451783" else "greenbank_cocorahs_2026-12.json"
        sample = _recorded("acis", name)
        rows = sample["data"]
        start, end = date.fromisoformat(query["sdate"]), date.fromisoformat(query["edate"])
        data = [[d.isoformat(), *rows[i % len(rows)][1:]] for i, d in enumerate(_days(start, end))]
        return {"meta": sample["meta"], "data": data}


@dataclass
class HistoryAdapter:
    client: httpx.AsyncClient
    provider_mode: str

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.client.aclose()

    async def _send(self, request: httpx.Request) -> dict[str, Any]:
        assert_outbound_allowed(self.provider_mode, str(request.url))
        response = await self.client.send(request)
        response.raise_for_status()
        body = dict(response.json())
        if body.get("error"):
            raise ValueError(f"history provider error: {body.get('reason') or body['error']}")
        return body


@dataclass
class Era5Adapter(HistoryAdapter):
    def _params(self, start: date, end: date) -> dict[str, str]:
        return {
            "latitude": f"{TOWN_LAT:.2f}",
            "longitude": f"{TOWN_LON:.2f}",
            "models": "era5",
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "wind_speed_unit": "ms",
        }

    async def daily(self, start: date, end: date) -> dict[str, Any]:
        """Local-day (America/Los_Angeles) summaries for the cell holding the town point."""
        params = {
            **self._params(start, end),
            "daily": ",".join(ERA5_DAILY),
            "timezone": "America/Los_Angeles",
        }
        return await self._send(self.client.build_request("GET", "/v1/archive", params=params))

    async def hourly(self, start: date, end: date) -> dict[str, Any]:
        params = {**self._params(start, end), "hourly": ",".join(ERA5_HOURLY), "timezone": "GMT"}
        return await self._send(self.client.build_request("GET", "/v1/archive", params=params))


@dataclass
class AcisAdapter(HistoryAdapter):
    async def daily(self, sid: str, start: date, end: date, elems: list[Any]) -> dict[str, Any]:
        body = {"sid": sid, "sdate": start.isoformat(), "edate": end.isoformat(), "elems": elems}
        return await self._send(self.client.build_request("POST", "/StnData", json=body))

    async def normals(self, sid: str) -> dict[str, Any]:
        """1991-2020 daily normals of max/min temperature and precipitation, by leap year."""
        elems = [{"name": n, "normal": "91"} for n in ("maxt", "mint", "pcpn")]
        body = {"sid": sid, "sdate": "2020-01-01", "edate": "2020-12-31", "elems": elems}
        return await self._send(self.client.build_request("POST", "/StnData", json=body))


def _client(settings: Settings, live: str, fixture: str, transport: Any) -> httpx.AsyncClient:
    fixtures = settings.provider_mode == "fixtures"
    return httpx.AsyncClient(
        base_url=fixture if fixtures else live,
        transport=retrying(
            transport or (FixtureTransport() if fixtures else None), fixtures=fixtures
        ),
        headers={"Accept": "application/json"},
        timeout=httpx.Timeout(60.0, connect=10.0),
    )


def build_era5_adapter(settings: Settings, transport: Any = None) -> Era5Adapter:
    return Era5Adapter(_client(settings, ERA5_URL, FIXTURE_ERA5, transport), settings.provider_mode)


def build_acis_adapter(settings: Settings, transport: Any = None) -> AcisAdapter:
    return AcisAdapter(_client(settings, ACIS_URL, FIXTURE_ACIS, transport), settings.provider_mode)
