"""ADR-0009 properties for forecasts.open_meteo (TASK-0049)."""

from __future__ import annotations

import random
from dataclasses import replace
from datetime import UTC, datetime, timedelta, timezone

import pytest
from hypothesis import given
from hypothesis import strategies as st

from forecasts.open_meteo import (
    DERIVED,
    SOURCE,
    VARIABLES,
    collection_slot,
    content_hash,
    model_hours,
    parse_hour,
    split_models,
)
from forecasts.vintages import ForecastHour

BASE = datetime(2026, 12, 25, tzinfo=UTC)
MODELS = ("m_one", "m_two", "m_three")
values = st.one_of(st.none(), st.floats(min_value=-50, max_value=150, allow_nan=False))


@st.composite
def payloads(draw: st.DrawFn) -> dict[str, object]:
    n = draw(st.integers(min_value=1, max_value=12))
    hourly: dict[str, object] = {
        "time": [(BASE + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M") for i in range(n)]
    }
    for model in MODELS:
        for variable in VARIABLES:
            if draw(st.booleans()):
                hourly[f"{variable}_{model}"] = draw(st.lists(values, min_size=n, max_size=n))
    return {"hourly": hourly}


@given(payloads())
def test_splitting_by_model_is_lossless(payload: dict[str, object]) -> None:
    vintages = split_models(payload, MODELS, BASE, BASE)
    hourly = payload["hourly"]
    assert isinstance(hourly, dict)
    by_model = {v.model: {h.valid_at: h for h in v.hours} for v in vintages}
    for model in MODELS:
        hours = by_model.get(model, {})
        for i, text in enumerate(hourly["time"]):
            at = parse_hour(text)
            row = {
                field: (hourly.get(f"{variable}_{model}") or [None] * (i + 1))[i]
                for variable, field in VARIABLES.items()
            }
            own = any(v is not None for f, v in row.items() if f not in DERIVED)
            assert (at in hours) == own
            if own:
                for field, value in row.items():
                    assert getattr(hours[at], field) == value
    assert all(v.source == SOURCE and v.issued_at == BASE and v.hours for v in vintages)


@given(
    st.lists(
        st.tuples(st.integers(0, 300), values), min_size=1, max_size=10, unique_by=lambda p: p[0]
    )
)
def test_content_hash_ignores_order_and_sees_every_value(
    pairs: list[tuple[int, float | None]],
) -> None:
    hours = [ForecastHour(BASE + timedelta(hours=h), temperature_c=v) for h, v in pairs]
    shuffled = hours[:]
    random.Random(len(hours)).shuffle(shuffled)
    assert content_hash(shuffled) == content_hash(hours)
    changed = [replace(hours[0], temperature_c=(hours[0].temperature_c or 0.0) + 0.5), *hours[1:]]
    assert content_hash(changed) != content_hash(hours)
    moved = [replace(hours[0], valid_at=hours[0].valid_at + timedelta(minutes=1)), *hours[1:]]
    assert content_hash(moved) != content_hash(hours)
    assert len(content_hash(hours)) == 64


@given(
    st.datetimes(
        min_value=datetime(2000, 1, 1), max_value=datetime(2100, 1, 1), timezones=st.just(UTC)
    )
)
def test_collection_slot_floors_to_three_hours(now: datetime) -> None:
    slot = collection_slot(now)
    assert slot <= now < slot + timedelta(hours=3)
    assert slot.hour % 3 == 0 and (slot.minute, slot.second, slot.microsecond) == (0, 0, 0)
    assert collection_slot(slot) == slot


def test_slot_handles_offsets_and_rejects_naive() -> None:
    pacific = datetime(2026, 12, 24, 20, 59, tzinfo=timezone(timedelta(hours=-8)))
    assert collection_slot(pacific) == datetime(2026, 12, 25, 3, tzinfo=UTC)
    with pytest.raises(ValueError, match="timezone-aware"):
        collection_slot(datetime(2026, 12, 25, 4))


def test_hours_are_utc_and_derived_values_ride_along() -> None:
    assert parse_hour("2026-12-25T05:00") == BASE.replace(hour=5)
    assert parse_hour("2026-12-24T21:00-08:00") == BASE.replace(hour=5)
    hourly = {
        "time": ["2026-12-25T00:00", "2026-12-25T01:00"],
        "temperature_2m_m": [4.0, None],
        "precipitation_probability_m": [30, 40],
        "wind_speed_10m_m": [True, None],
    }
    [hour] = model_hours(hourly, "m")
    assert (hour.temperature_c, hour.precip_probability_pct, hour.wind_speed_ms) == (
        4.0,
        30.0,
        None,
    )
    assert model_hours(hourly, "absent") == ()
    assert split_models({}, ["m"], BASE, BASE) == []
