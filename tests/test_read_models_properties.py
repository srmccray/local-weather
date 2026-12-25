"""ADR-0009 properties for ingestion.read_models (TASK-0031)."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from hypothesis import given
from hypothesis import strategies as st

from core.location import TOWN_POINT
from forecasts.vintages import HOUR, ForecastHour, Vintage
from ingestion.freshness import FreshnessEntry
from ingestion.read_models import (
    NAMES,
    PRIMARY_CANDIDATES,
    PRIMARY_MAX_AGE,
    ReadModelInputs,
    encode,
    latest_by_station,
    primary_station,
    render,
)
from observations.aggregate import (
    ObservationKey,
    ObservationRecord,
    ObservationValues,
    StoredObservation,
)

ZONE = ZoneInfo("America/Los_Angeles")
NOW = datetime(2026, 12, 25, 18, tzinfo=UTC)
STATIONS = (*PRIMARY_CANDIDATES, "C1035")
ages = st.integers(min_value=0, max_value=6 * 60)


def obs(station: str, minutes_old: int, temp: float | None = 5.0) -> StoredObservation:
    at = NOW - timedelta(minutes=minutes_old)
    key = ObservationKey(f"nws:{station}", station, at)
    values = ObservationValues(temperature_c=temp, qc=(("temperature_c", "V"),))
    return StoredObservation(ObservationRecord(key, values, at), 1)


@st.composite
def histories(draw: st.DrawFn) -> dict[str, list[StoredObservation]]:
    chosen = draw(st.lists(st.sampled_from(STATIONS), unique=True, max_size=len(STATIONS)))
    return {
        s: [
            obs(s, a)
            for a in sorted(draw(st.lists(ages, min_size=1, max_size=4, unique=True)), reverse=True)
        ]
        for s in chosen
    }


@given(histories())
def test_primary_is_present_and_follows_age_only(
    history: dict[str, list[StoredObservation]],
) -> None:
    latest = latest_by_station(history)
    primary = primary_station(latest, NOW)
    if not latest:
        assert primary is None
        return
    assert primary in latest
    age = {s: NOW - o.record.key.observed_at for s, o in latest.items()}
    fresh = [s for s in PRIMARY_CANDIDATES if s in age and age[s] < PRIMARY_MAX_AGE]
    pool = fresh or list(latest)
    assert age[primary] == min(age[s] for s in pool)
    # Only ages matter: changing every value leaves the choice unchanged.
    rewritten = {
        s: [obs(s, int((NOW - o.record.key.observed_at).total_seconds() // 60), None) for o in rows]
        for s, rows in history.items()
    }
    assert primary_station(latest_by_station(rewritten), NOW) == primary


def test_cwop_is_primary_only_when_no_airport_is_fresh() -> None:
    fresh_cwop = {"C1035": obs("C1035", 5), "K0S9": obs("K0S9", 120)}
    assert primary_station(fresh_cwop, NOW) == "C1035"
    with_airport = {**fresh_cwop, "KNUW": obs("KNUW", 89)}
    assert primary_station(with_airport, NOW) == "KNUW"
    at_limit = {**fresh_cwop, "KNUW": obs("KNUW", 90)}
    assert primary_station(at_limit, NOW) == "C1035"
    assert primary_station({}, NOW) is None


def vintage(n: int) -> Vintage:
    hours = tuple(
        ForecastHour(NOW + i * HOUR, temperature_c=float(i), precip_mm=0.25) for i in range(n)
    )
    return Vintage("nws", "gridpoint", NOW - HOUR, NOW, hours)


@given(histories(), st.integers(min_value=0, max_value=200))
def test_rendering_is_deterministic(history: dict[str, list[StoredObservation]], n: int) -> None:
    entries = [FreshnessEntry("nws-observations", "fresh", NOW, NOW - HOUR)]
    inputs = ReadModelInputs(history, vintage(n) if n else None, entries)
    first = render(inputs, NOW, ZONE)
    reordered = ReadModelInputs(dict(reversed(list(history.items()))), inputs.vintage, entries)
    assert render(reordered, NOW, ZONE) == first == render(inputs, NOW, ZONE)
    assert sorted(first) == sorted(NAMES)
    for body in first.values():
        doc = json.loads(body)
        assert doc["schema"] == 1 and doc["generated_at"] == NOW.isoformat()
        assert doc["location"] == {
            "label": TOWN_POINT.label,
            "latitude": 48.09,
            "longitude": -122.58,
        }
        assert body == encode(doc)
    hourly = json.loads(first["hourly.json"])
    assert len(hourly["hours"]) == min(n, 48)
    daily = json.loads(first["daily.json"])
    assert len(daily["days"]) <= 7
    assert (hourly["forecast"] is None) == (n == 0)


def test_documents_have_the_expected_shape() -> None:
    history = {"K0S9": [obs("K0S9", 200), obs("K0S9", 30)], "C1035": [obs("C1035", 2000)]}
    files = render(ReadModelInputs(history, vintage(60)), NOW, ZONE)
    now = json.loads(files["now.json"])
    assert now["primary"] == "K0S9" and set(now["stations"]) == {"K0S9", "C1035"}
    k0s9 = now["stations"]["K0S9"]
    assert k0s9["observed_at"] == (NOW - timedelta(minutes=30)).isoformat()
    assert k0s9["qc"] == {"temperature_c": "V"} and k0s9["revision"] == 1
    assert k0s9["temperature_c"] == 5.0 and k0s9["description"] is None
    hourly = json.loads(files["hourly.json"])
    assert [o["observed_at"] for o in hourly["observations"]] == [
        (NOW - timedelta(minutes=200)).isoformat(),
        (NOW - timedelta(minutes=30)).isoformat(),
    ]
    assert hourly["hours"][0] == {
        **hourly["hours"][0],
        "valid_at": NOW.isoformat(),
        "temperature_c": 0.0,
    }
    assert hourly["forecast"] == {
        "source": "nws",
        "model": "gridpoint",
        "issued_at": (NOW - HOUR).isoformat(),
    }
    daily = json.loads(files["daily.json"])
    assert daily["days"][0]["day"] == date(2026, 12, 25).isoformat()
    # Compact separators: the only spaces are inside label and station-name strings.
    compact = files["now.json"].replace(b"Greenbank, WA", b"")
    for name in now["station_names"].values():
        compact = compact.replace(name.encode(), b"")
    assert now["sources"] == [] and b" " not in compact


def test_history_older_than_a_day_is_left_out() -> None:
    history = {"K0S9": [obs("K0S9", 24 * 60 + 1), obs("K0S9", 24 * 60), obs("K0S9", 10)]}
    hourly = json.loads(render(ReadModelInputs(history, None), NOW, ZONE)["hourly.json"])
    assert len(hourly["observations"]) == 2


def test_encode_rejects_unknown_types() -> None:
    with pytest.raises(TypeError, match="not JSON serializable"):
        encode({"x": object()})
