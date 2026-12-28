"""TASK-0079 invariants for the fail-closed location redactor (composition.redact).

The home point is synthetic; town-level values come from ``core.location``.
"""

from __future__ import annotations

from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

from composition.redact import DROPPED, TOLERANCE, LocationLeak, near_home, redact, rewrite_url
from core.location import TOWN_POINT, HomeLocation, PublicLocation

HOME = HomeLocation(47.6062, -122.3321, 123.4)
TOWN = f"{TOWN_POINT.latitude},{TOWN_POINT.longitude}"

keys = st.one_of(
    st.sampled_from(sorted(DROPPED | {k.upper() for k in DROPPED} | {"Latitude", "Elevation"})),
    st.text("abcdefgh_@", min_size=1, max_size=6),
)
coords = st.sampled_from([HOME.latitude, HOME.longitude, HOME.latitude + 0.0004, -HOME.longitude])
leaves = st.one_of(
    st.none(),
    st.booleans(),
    st.integers(-1000, 1000),
    st.floats(-500, 500, allow_nan=False),
    coords,
    st.text(max_size=12),
    st.sampled_from([
        f"https://api.weather.gov/points/{HOME.latitude},{HOME.longitude}",
        f"https://x.test/v1?latitude={HOME.latitude}&longitude={HOME.longitude}&elevation=123.4",
        f"https://x.test/q?lat={HOME.latitude}&lon={HOME.longitude}",
        f"note {HOME.latitude}",
    ]),
)  # fmt: skip
trees = st.recursive(
    leaves,
    lambda inner: st.one_of(st.lists(inner, max_size=4), st.dictionaries(keys, inner, max_size=4)),
    max_leaves=20,
)


def walk(value: Any) -> list[Any]:
    """Every key and leaf in ``value``."""
    if isinstance(value, dict):
        return [x for k, v in value.items() for x in [k, *walk(v)]]
    if isinstance(value, list):
        return [x for v in value for x in walk(v)]
    return [value]


@given(trees)
def test_home_never_survives(tree: Any) -> None:
    try:
        out = redact(tree, HOME)
    except LocationLeak as err:
        assert str(HOME.latitude) not in str(err) and str(HOME.longitude) not in str(err)
        return
    for item in walk(out):
        if isinstance(item, bool) or item is None:
            continue
        if isinstance(item, int | float):
            assert not near_home(item, HOME)
        else:
            assert str(abs(HOME.latitude)) not in item and str(abs(HOME.longitude)) not in item


@given(trees)
def test_idempotent(tree: Any) -> None:
    try:
        once = redact(tree, HOME)
    except LocationLeak:
        return
    assert redact(once, HOME) == once


def _keys(value: Any) -> set[str]:
    if isinstance(value, dict):
        return {str(k) for k in value} | {k for v in value.values() for k in _keys(v)}
    if isinstance(value, list):
        return {k for v in value for k in _keys(v)}
    return set()


@given(trees)
def test_dropped_keys_are_gone(tree: Any) -> None:
    try:
        out = redact(tree, HOME)
    except LocationLeak:
        return
    assert not {k.lower() for k in _keys(out)} & DROPPED


@given(st.floats(-180, 180, allow_nan=False))
def test_tolerance_is_both_signs(x: float) -> None:
    expected = any(abs(abs(x) - abs(c)) <= TOLERANCE for c in (HOME.latitude, HOME.longitude))
    assert near_home(x, HOME) is expected


def test_open_meteo_and_nws_payloads_by_hand() -> None:
    lat, lon = HOME.latitude, HOME.longitude
    payload = {
        "latitude": lat,
        "longitude": lon,
        "elevation": 123.4,
        "generationtime_ms": 0.12,
        "hourly": {"time": ["2026-12-20T00:00"], "temperature_2m": [4.1]},
        "geometry": {"type": "Point", "coordinates": [lon, lat]},
        "properties": {
            "forecast": f"https://api.weather.gov/points/{lat},{lon}/forecast",
            "encoded": f"https://api.weather.gov/points/{lat}%2C{lon}",
            "Model": f"https://x.test/v1?Latitude={lat}&LONGITUDE={lon}&Elevation=123&x=1",
            "query": f"https://x.test/q?lat={lat};lon={lon}",
        },
    }
    out = redact(payload, HOME)
    assert out == {
        "generationtime_ms": 0.12,
        "hourly": {"time": ["2026-12-20T00:00"], "temperature_2m": [4.1]},
        "properties": {
            "forecast": f"https://api.weather.gov/points/{TOWN}/forecast",
            "encoded": f"https://api.weather.gov/points/{TOWN}",
            "Model": (
                f"https://x.test/v1?Latitude={TOWN_POINT.latitude}"
                f"&LONGITUDE={TOWN_POINT.longitude}&Elevation=50&x=1"
            ),
            "query": f"https://x.test/q?lat={TOWN_POINT.latitude};lon={TOWN_POINT.longitude}",
        },
    }
    assert payload["latitude"] == lat  # the input is not changed


@pytest.mark.parametrize(
    ("value", "path"),
    [
        ({"a": [1, {"b": HOME.latitude}]}, "a[1].b"),
        ({"a": {"note": f"at {HOME.longitude}"}}, "a.note"),
        ([0, -HOME.longitude], "[1]"),
        (HOME.latitude + TOLERANCE * 0.9, ""),
        ({f"k{HOME.latitude}": 1}, f"k{HOME.latitude}"),
        ({"x": (HOME.latitude,)}, "x[0]"),
    ],
)
def test_leaks_name_the_path(value: Any, path: str) -> None:
    with pytest.raises(LocationLeak) as err:
        redact(value, HOME)
    assert err.value.path == path
    assert str(err.value) == f"home position at {path or '<root>'}"


def test_what_passes() -> None:
    near = HOME.latitude + TOLERANCE * 1.5
    assert redact([near, "48.1 °C", 47.6, 5, True, None], HOME) == [
        near,
        "48.1 °C",
        47.6,
        5,
        True,
        None,
    ]
    measured = {"humidity_pct": HOME.latitude, "other": {"humidity_pct": [HOME.longitude]}}
    assert redact(measured, HOME, measured={"humidity_pct"}) == measured
    with pytest.raises(LocationLeak):
        redact({"humidity_pct": f"{HOME.latitude}"}, HOME, measured={"humidity_pct"})
    with pytest.raises(LocationLeak):
        redact({"temperature": HOME.latitude}, HOME, measured={"humidity_pct"})
    with pytest.raises(TypeError, match="not a JSON value at a"):
        redact({"a": object()}, HOME)
    with pytest.raises(TypeError, match="<root>"):
        redact(object(), HOME)
    elsewhere = PublicLocation("Elsewhere", 1.5, -2.5)
    assert (
        rewrite_url("/points/9.9,8.8?lat=1&lon=2", elsewhere) == "/points/1.5,-2.5?lat=1.5&lon=-2.5"
    )
    assert redact("/points/9.9,8.8", HOME, town=elsewhere) == "/points/1.5,-2.5"
    assert rewrite_url("plat=3&clone=4&elevations=7") == "plat=3&clone=4&elevations=7"
    assert rewrite_url("/points/48,-122") == f"/points/{TOWN}"
