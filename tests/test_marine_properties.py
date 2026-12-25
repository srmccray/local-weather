"""Properties of the pure marine parsing (TASK-0024)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from forecasts.marine import (
    KT_TO_MS,
    ZONES,
    MarineHour,
    MarinePeriod,
    Waves,
    Wind,
    marine_doc,
    parse_open_meteo,
    parse_zone,
    period_doc,
    waves,
    wind,
)

names = st.text(st.characters(codec="ascii", categories=["L", "Zs"]), min_size=1, max_size=12)


@given(st.lists(st.tuples(st.integers(1, 30), names), max_size=14, unique_by=lambda p: p[0]))
def test_parsing_never_drops_a_period(periods: list[tuple[int, str]]) -> None:
    payload = {
        "updated": "2026-12-25T12:48:00-08:00",
        "periods": [{"number": n, "name": m, "detailedForecast": f"{m}."} for n, m in periods],
    }
    parsed = parse_zone("PZZ133", payload)
    assert [(p.number, p.name) for p in parsed] == sorted(periods)
    assert all(p.issued_at == datetime(2026, 12, 25, 20, 48, tzinfo=UTC) for p in parsed)
    # The GeoJSON spelling (under ``properties``) parses the same.
    assert parse_zone("PZZ133", {"properties": payload}) == parsed


@given(st.text(max_size=200))
def test_wind_and_waves_never_raise(text: str) -> None:
    w, v = wind(text), waves(text)
    assert w is None or isinstance(w, Wind)
    assert v is None or isinstance(v, Waves)


directions = st.sampled_from(["N", "NE", "SE", "SSW", "W", "NW", "variable"])


@given(directions, st.integers(0, 60), st.integers(0, 30), st.one_of(st.none(), st.integers(1, 30)))
def test_wind_orders_its_speeds(direction: str, low: int, spread: int, extra: int | None) -> None:
    gust = None if extra is None else low + spread + extra
    text = f"{direction} wind {low} to {low + spread} kt"
    text += f" with gusts up to {gust} kt." if gust else ". Waves around 2 ft or less."
    w = wind(text)
    assert w is not None
    assert w.min_kt == low and w.max_kt == low + spread and w.gust_kt == gust
    assert w.min_kt <= w.max_kt <= (w.gust_kt if w.gust_kt is not None else w.max_kt)
    doc = w.doc()
    assert doc["min_ms"] == round(low * KT_TO_MS, 2)
    assert doc["max_ms"] == round((low + spread) * KT_TO_MS, 2)
    assert doc["gust_ms"] == (None if gust is None else round(gust * KT_TO_MS, 2))
    assert w.direction == ("variable" if direction == "variable" else direction)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("SE wind 10 to 15 kt, becoming E 15 to 25 kt after midnight.", Wind("SE", 10, 15, None)),
        ("W wind 5 kt or less. Waves 1 ft or less.", Wind("W", 0, 5, None)),
        ("Variable wind 5 kt. Waves around 1 ft.", Wind("variable", 5, 5, None)),
        ("S wind 25 to 35 kt with gusts up to 45 kt.", Wind("S", 25, 35, 45)),
        ("S wind 20 kt, rising to 30 kt with gusts to 40 kt.", Wind("S", 20, 20, 40)),
        ("nw wind 15 to 10 kt.", Wind("NW", 10, 15, None)),
        ("Light wind. Waves 1 ft or less.", Wind(None, 0, 5, None)),
        ("Patchy fog.", None),
        ("SE wind 10 to 15 kt. A chance of gusts to 30 kt in showers.", Wind("SE", 10, 15, None)),
    ],
)
def test_wind_reads_the_first_clause(text: str, expected: Wind | None) -> None:
    assert wind(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Waves around 2 ft or less.", Waves(0, 2)),
        ("Waves 3 to 4 ft. Rain.", Waves(3, 4)),
        ("Seas 3 ft.", Waves(3, 3)),
        ("Wind waves 2 to 1 ft.", Waves(1, 2)),
        ("Waves around 3 ft in the evening, then around 2 ft or less.", Waves(3, 3)),
        ("SE wind 10 kt.", None),
    ],
)
def test_waves_reads_the_first_clause(text: str, expected: Waves | None) -> None:
    assert waves(text) == expected


def test_waves_doc_converts_feet() -> None:
    assert Waves(0, 2).doc() == {"min_ft": 0, "max_ft": 2, "min_m": 0.0, "max_m": 0.61}
    assert Waves(3, 4).doc()["min_m"] == 0.91


def test_open_meteo_hours_skip_empty_and_keep_partial() -> None:
    payload = {
        "hourly": {
            "time": ["2026-12-25T00:00", "2026-12-25T01:00", "2026-12-25T02:00"],
            "wave_height": [0.4, None, 0.5],
            "wave_period": [3.1, None, None],
            "wave_direction": [140, None, 150],
            "sea_surface_temperature": [9.2, None, 9.1],
        }
    }
    hours = parse_open_meteo(payload)
    assert [h.time.hour for h in hours] == [0, 2]
    assert hours[0] == MarineHour(datetime(2026, 12, 25, tzinfo=UTC), 0.4, 3.1, 140.0, 9.2)
    assert hours[1].wave_period_s is None and isinstance(hours[1].wave_dir_deg, float)
    short = {"hourly": {"time": ["2026-12-25T00:00"], "wave_height": [0.3]}}
    assert parse_open_meteo(short) == [
        MarineHour(datetime(2026, 12, 25, tzinfo=UTC), 0.3, None, None, None)
    ]


def test_marine_doc_orders_zones_and_filters() -> None:
    now = datetime(2026, 12, 25, 21, 10, tzinfo=UTC)
    issued = datetime(2026, 12, 25, 20, 48, tzinfo=UTC)
    period = MarinePeriod("PZZ134", 1, "Tonight", "S wind 10 kt. Seas 2 ft.", issued)
    hours = [
        MarineHour(now.replace(minute=0) + timedelta(hours=h), 0.5, 3.0, 180.0, 9.0)
        for h in range(-3, 30)
    ]
    alerts = [
        {"event": "Gale Warning", "zones": ["PZZ134"]},
        {"event": "Wind Advisory", "zones": ["WAZ333"]},
        {"event": "Small Craft Advisory", "zones": ["PZZ133", "PZZ135"]},
    ]
    doc = marine_doc({"PZZ134": [period]}, hours, alerts, now, count=5)
    assert [z["zone"] for z in doc["zones"]] == list(ZONES)
    assert doc["zones"][0] == {
        "zone": "PZZ133",
        "name": "Northern Inland Waters (Saratoga Passage)",
        "issued_at": None,
        "periods": [],
    }
    assert doc["zones"][1]["issued_at"] == issued
    assert doc["zones"][1]["periods"] == [period_doc(period)]
    assert period_doc(period)["wind"] == Wind("S", 10, 10, None).doc()
    assert period_doc(period)["waves"] == Waves(2, 2).doc()
    assert [h["time"] for h in doc["hours"]] == [
        now.replace(minute=0) + timedelta(hours=h) for h in range(5)
    ]
    assert {h["kind"] for h in doc["hours"]} == {"model"}
    assert [a["event"] for a in doc["alerts"]] == ["Gale Warning", "Small Craft Advisory"]
    assert len(marine_doc({}, hours, [], now)["hours"]) == 24
    blank = period_doc(MarinePeriod("PZZ133", 2, "Sat", "Patchy fog.", None))
    assert blank["wind"] is None and blank["waves"] is None
