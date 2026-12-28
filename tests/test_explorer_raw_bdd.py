"""US-0079 scenarios: raw records and CSV export through the location redactor (TASK-0079).

The "precise" home point here is synthetic (downtown Seattle), configured in test settings; the
real one never appears in the repo (ADR-0021).
"""

from __future__ import annotations

import asyncio
import csv
import io
import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, scenarios, then, when

from composition.redact import near_home
from core.location import TOWN_POINT, HomeLocation
from ingestion.archive import ArchiveBatch, ArchivedFetch, FileArchive, encode
from ingestion.archive_keys import archive_key
from observations.aggregate import ObservationKey, ObservationRecord, ObservationValues
from observations.store import ObservationStore
from tests.identity_sandbox import signed_in_client
from tests.test_history_rollups_bdd import settings_for

scenarios("explorer_raw.feature")

PRECISE = HomeLocation(47.6062, -122.3321, 123.4)
TEXTS = ("47.6062", "122.3321", "123.4")
FETCHED = datetime(2026, 12, 20, 6, 0, 5, tzinfo=UTC)
STARTED = FETCHED - timedelta(seconds=4)
TIMES = [FETCHED - timedelta(hours=h) for h in (3, 2, 1)]
TIMES = [t.replace(minute=53, second=0) for t in TIMES]


@pytest.fixture
def world(database_url: str, tmp_path: Path) -> dict[str, Any]:
    settings = settings_for(database_url, tmp_path).model_copy(
        update={"home_lat": PRECISE.latitude, "home_lon": PRECISE.longitude,
                "home_elevation_m": PRECISE.elevation_m}
    )  # fmt: skip
    return {"db": database_url, "settings": settings, "archive": tmp_path / "archive"}


def view_params() -> dict[str, str]:
    """The KPAE temperature view over the last day."""
    start = (FETCHED - timedelta(days=1)).isoformat()
    return {
        "variable": "temperature_c",
        "station": "KPAE",
        "from": start,
        "to": FETCHED.isoformat(),
    }


def owner_get(world: dict[str, Any], path: str, params: Any) -> Any:
    with signed_in_client(world["settings"]) as client:
        return client.get(path, params=params)


def store_rows(world: dict[str, Any]) -> None:
    records = [
        ObservationRecord(
            ObservationKey("nws:KPAE", "KPAE", t),
            ObservationValues(
                temperature_c=4.0 + i, humidity_pct=47.6062, qc=(("temperature_c", "V"),)
            ),
            FETCHED,
        )
        for i, t in enumerate(TIMES)
    ]  # A humidity equal to the home latitude is a measurement, not a position.

    async def go() -> None:
        store = ObservationStore.from_url(
            world["db"], clock=lambda: FETCHED + timedelta(seconds=30)
        )
        try:
            await store.record_observations("nws-observations", records)
        finally:
            await store.dispose()

    asyncio.run(go())


def feature(t: datetime, note: str | None = None) -> dict[str, Any]:
    lat, lon = PRECISE.latitude, PRECISE.longitude
    props: dict[str, Any] = {
        "timestamp": t.isoformat(),
        "station": "https://api.weather.gov/stations/KPAE",
        "elevation": {"unitCode": "wmoUnit:m", "value": PRECISE.elevation_m},
        "temperature": {"unitCode": "wmoUnit:degC", "value": 4.0},
        "forecastPoint": f"https://api.weather.gov/points/{lat},{lon}",
        "modelLink": f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&elevation=123.4",
        "Relative": {"Latitude": lat, "LON": lon},
    }  # fmt: skip
    if note is not None:
        props["rawMessage"] = note
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [lon, lat]},
        "properties": props,
    }


def archive(world: dict[str, Any], features: list[dict[str, Any]]) -> None:
    lat, lon = PRECISE.latitude, PRECISE.longitude
    fetches = (
        ArchivedFetch(
            "https://api.weather.gov/stations/KPAE/observations?start=2026-12-19T06:00:00Z",
            FETCHED,
            200,
            {"type": "FeatureCollection", "features": features},
        ),
        ArchivedFetch(
            f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}",
            FETCHED,
            200,
            {"latitude": lat, "longitude": lon, "elevation": PRECISE.elevation_m, "hourly": {}},
        ),
    )
    key = archive_key("nws", STARTED)
    asyncio.run(
        FileArchive(world["archive"]).put(key, encode(ArchiveBatch("nws", STARTED, fetches)))
    )


@given("archived NWS and Open-Meteo payloads that echo the precise request position")
def echoing(world: dict[str, Any]) -> None:
    store_rows(world)
    archive(world, [feature(t) for t in TIMES])


@given("the KPAE temperature panel")
def panel(world: dict[str, Any]) -> None:
    store_rows(world)
    archive(world, [feature(t) for t in TIMES])
    params = view_params()
    world["series"] = owner_get(world, "/api/v1/series", params).json()


@given("an archived payload that hides the precise latitude in free text")
def hidden(world: dict[str, Any]) -> None:
    store_rows(world)
    archive(world, [feature(TIMES[0], note=f"KPAE 200553Z AUTO near {PRECISE.latitude}N")])


def record(world: dict[str, Any], at: datetime) -> Any:
    return owner_get(world, "/api/v1/records", {"station": "KPAE", "at": at.isoformat()})


@when("Wren views a raw record and exports the current view as CSV")
def view_and_export(world: dict[str, Any]) -> None:
    world["record"] = record(world, TIMES[1])
    params = view_params()
    world["export"] = owner_get(world, "/api/v1/export.csv", params)


@when("Wren activates a point")
def activate(world: dict[str, Any]) -> None:
    point = world["series"]["series"][0]["points"][0]
    world["record"] = record(world, datetime.fromisoformat(point["t"]))


@when("Wren views that raw record")
def view_hidden(world: dict[str, Any], caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.ERROR, logger="composition.explorer_raw"):
        world["record"] = record(world, TIMES[0])
    world["log"] = caplog.text


def numbers_and_texts(value: Any, path: str = "") -> list[tuple[str, Any]]:
    if isinstance(value, dict):
        return [
            x
            for k, v in value.items()
            for x in [(f"{path}.{k}", k), *numbers_and_texts(v, f"{path}.{k}")]
        ]
    if isinstance(value, list):
        return [x for i, v in enumerate(value) for x in numbers_and_texts(v, f"{path}[{i}]")]
    return [(path, value)]  # fmt: skip


@then("no field in the record or the export holds the precise latitude, longitude or elevation")
def nothing_precise(world: dict[str, Any]) -> None:
    rec, export = world["record"], world["export"]
    assert rec.status_code == 200, rec.text
    assert export.status_code == 200
    assert export.headers["content-disposition"].startswith("attachment;")
    rows = list(csv.DictReader(io.StringIO(export.text)))
    assert [r["time"] for r in rows] == [t.isoformat() for t in TIMES]
    assert {r["station"] for r in rows} == {"KPAE"} and rows[0]["value"] == "4.0"
    body = rec.json()
    for path, value in numbers_and_texts(body) + [
        (f"csv[{i}]", v) for i, r in enumerate(rows) for v in r.values()
    ]:
        if path.endswith("values.humidity_pct"):
            continue  # the stored measurement deliberately equal to the home latitude
        text = str(value)
        assert not any(s in text for s in TEXTS), path
        if isinstance(value, int | float) and not isinstance(value, bool):
            assert not near_home(float(value), PRECISE), path
    assert body["values"]["humidity_pct"] == PRECISE.latitude
    payload = body["archived"]["payload"]
    assert "geometry" not in payload and "elevation" not in payload["properties"]
    assert payload["properties"]["Relative"] == {}
    world["payload"] = payload


@then("coordinate-bearing URLs show the town-level point instead")
def town_urls(world: dict[str, Any]) -> None:
    props = world["payload"]["properties"]
    town = f"{TOWN_POINT.latitude},{TOWN_POINT.longitude}"
    assert props["forecastPoint"] == f"https://api.weather.gov/points/{town}"
    assert props["modelLink"] == (
        f"https://api.open-meteo.com/v1/forecast?latitude={TOWN_POINT.latitude}"
        f"&longitude={TOWN_POINT.longitude}&elevation=50"
    )


SHEET = (
    "the record sheet shows the stored row, its fetch time, revision and QC,"
    " and the run that ingested it"
)


@then(SHEET)
def provenance(world: dict[str, Any]) -> None:
    rec = world["record"]
    assert rec.status_code == 200, rec.text
    body = rec.json()
    assert (body["source"], body["station"], body["kind"]) == ("nws:KPAE", "KPAE", "observed")
    assert datetime.fromisoformat(body["observed_at"]) == TIMES[0]
    assert datetime.fromisoformat(body["fetched_at"]) == FETCHED
    assert body["revision"] == 1 and body["qc"] == {"temperature_c": "V"}
    assert body["values"]["temperature_c"] == 4.0 and "qc" not in body["values"]
    run = body["run"]
    assert (run["provider"], run["status"], run["rows_inserted"]) == (
        "nws-observations",
        "succeeded",
        3,
    )
    archived = body["archived"]
    assert archived["key"] == archive_key("nws", STARTED)
    assert archived["url"].startswith("https://api.weather.gov/stations/KPAE/observations")
    assert archived["payload"]["properties"]["temperature"]["value"] == 4.0
    assert rec.headers["cache-control"] == "private, max-age=60"
    missing = record(world, TIMES[0] + timedelta(minutes=1))
    assert missing.status_code == 404


@then("the record is refused with a server error and the log names the field, not the value")
def refused(world: dict[str, Any]) -> None:
    rec = world["record"]
    assert rec.status_code == 500
    assert not any(s in rec.text for s in TEXTS)
    assert "archived.payload.properties.rawMessage" in world["log"]
    assert not any(s in world["log"] for s in TEXTS)
