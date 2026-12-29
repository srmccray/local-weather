"""TASK-0119 invariants: the blend never shows an unexplained mix (PRD-0019 outcome 3)."""

from __future__ import annotations

from dataclasses import fields
from datetime import UTC, datetime, timedelta

from hypothesis import given
from hypothesis import strategies as st

from forecasts.blend import blend, nws_values
from forecasts.selection import FALLBACK, FIELDS, Pick
from forecasts.vintages import ForecastHour, Vintage

T0 = datetime(2027, 1, 20, tzinfo=UTC)
values = st.one_of(st.none(), st.floats(-20, 40, allow_nan=False))
pops = st.one_of(st.none(), st.floats(0, 100, allow_nan=False))


def hour_at(
    i: int, temp: float | None, pop: float | None, other: float | None = 7.0
) -> ForecastHour:
    return ForecastHour(
        T0 + timedelta(hours=i),
        temperature_c=temp,
        precip_probability_pct=pop,
        dewpoint_c=other,
        wind_speed_ms=other,
    )


def vintage(source: str, model: str, rows: list[tuple[int, float | None, float | None]]) -> Vintage:
    return Vintage(source, model, T0, T0, tuple(hour_at(i, t, p, 1.0) for i, t, p in rows))


rows = st.lists(st.tuples(st.integers(0, 47), values, pops), max_size=48, unique_by=lambda r: r[0])
biases = st.sampled_from([0.0, 0.3, -0.45, 1.27, 2.0, -2.0])


@given(rows, rows, rows, biases, st.integers(0, 48))
def test_every_value_is_the_chosen_value_minus_the_bias_or_nws(
    nws_rows, temp_rows, rain_rows, bias, since_h
):
    nws = vintage("nws", "gridpoint", nws_rows)
    ecmwf = vintage("open-meteo", "ecmwf_ifs025", temp_rows)
    hrrr = vintage("open-meteo", "gfs_hrrr", rain_rows)
    since = T0 + timedelta(hours=since_h)
    picks = {
        "temperature": (
            Pick("temperature", "open-meteo", "ecmwf_ifs025", bias, "best", False),
            ecmwf,
        ),
        "rain_chance": (Pick("rain_chance", "open-meteo", "gfs_hrrr", 0.0, "best", False), hrrr),
    }
    got = blend(nws, picks, since)
    chosen = {"temperature": ecmwf, "rain_chance": hrrr}
    assert [h.valid_at for h in got.vintage.hours] == [h.valid_at for h in nws.hours]
    expected_filled = {"temperature": 0, "rain_chance": 0}
    for mine, out in zip(nws.hours, got.vintage.hours, strict=True):
        for variable, field in FIELDS.items():
            theirs = next((h for h in chosen[variable].hours if h.valid_at == mine.valid_at), None)
            value = getattr(theirs, field) if theirs else None
            shift = bias if variable == "temperature" else 0.0
            if value is None:
                assert getattr(out, field) == getattr(mine, field)
                expected_filled[variable] += mine.valid_at > since
            else:
                assert getattr(out, field) == (round(value - shift, 2) if shift else value)
        # Every field that is not picked stays NWS's.
        for f in fields(ForecastHour):
            if f.name not in FIELDS.values():
                assert getattr(out, f.name) == getattr(mine, f.name)
    assert got.filled == expected_filled
    assert (got.vintage.source, got.vintage.model) == FALLBACK


@given(rows, rows)
def test_a_fallback_pick_or_a_missing_vintage_changes_nothing(nws_rows, other_rows):
    nws = vintage("nws", "gridpoint", nws_rows)
    other = vintage("open-meteo", "ecmwf_ifs025", other_rows)
    fallback = Pick("temperature", *FALLBACK, 0.0, "3 of 14 days scored", True)
    assert blend(nws, {"temperature": (fallback, other)}).vintage == nws
    missing = Pick("temperature", "open-meteo", "ecmwf_ifs025", 0.5, "best", False)
    assert blend(nws, {"temperature": (missing, None)}).vintage == nws
    assert blend(nws, {}).filled == {}


def test_nws_values() -> None:
    assert nws_values(hour_at(0, 4.5, 30.0)) == {
        "temperature_nws_c": 4.5,
        "precip_probability_nws_pct": 30.0,
    }
