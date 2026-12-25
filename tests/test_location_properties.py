"""ADR-0009 properties for core.location (ADR-0021)."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from core.location import (
    GREENBANK_NWS,
    PUBLIC_LABEL,
    HomeLocation,
    coarsen,
    public_projection,
    validate_latitude,
    validate_longitude,
)
from core.settings import Settings

lats = st.floats(min_value=-90, max_value=90, allow_nan=False)
lons = st.floats(min_value=-180, max_value=180, allow_nan=False)


def decimals(value: float) -> int:
    text = repr(value)
    return len(text.partition(".")[2]) if "e" not in text else 99


@given(lats, lons)
def test_projection_is_within_0006_degrees_and_has_at_most_2_decimals(
    lat: float, lon: float
) -> None:
    public = public_projection(HomeLocation(lat, lon))
    assert public.label == PUBLIC_LABEL
    assert abs(public.latitude - lat) <= 0.006
    assert abs(public.longitude - lon) <= 0.006
    assert decimals(public.latitude) <= 2
    assert decimals(public.longitude) <= 2


@given(st.floats(min_value=-1000, max_value=1000, allow_nan=False))
def test_coarsen_is_idempotent_and_never_negative_zero(value: float) -> None:
    once = coarsen(value)
    assert coarsen(once) == once
    assert repr(once) != "-0.0"


def test_coarsen_rounds_to_two_decimals() -> None:
    assert coarsen(47.6205063) == 47.62
    assert coarsen(-122.3492774) == -122.35
    assert repr(coarsen(-0.001)) == "0.0"


@given(
    st.one_of(st.floats(min_value=90.0001), st.floats(max_value=-90.0001), st.just(float("nan")))
)
def test_out_of_range_latitude_is_rejected(lat: float) -> None:
    with pytest.raises(ValueError, match="latitude"):
        validate_latitude(lat)
    with pytest.raises(ValueError, match="latitude"):
        HomeLocation(lat, 0.0)


@given(
    st.one_of(st.floats(min_value=180.0001), st.floats(max_value=-180.0001), st.just(float("inf")))
)
def test_out_of_range_longitude_is_rejected(lon: float) -> None:
    with pytest.raises(ValueError, match="longitude"):
        validate_longitude(lon)
    with pytest.raises(ValueError, match="longitude"):
        HomeLocation(0.0, lon)


@given(lats, lons)
def test_bounds_are_inclusive(lat: float, lon: float) -> None:
    assert validate_latitude(lat) == lat
    assert validate_longitude(lon) == lon
    for edge in (-90.0, 90.0):
        assert validate_latitude(edge) == edge
    for edge in (-180.0, 180.0):
        assert validate_longitude(edge) == edge


def test_precise_location_never_appears_in_repr() -> None:
    home = HomeLocation(47.6205063, -122.3492774, 158.0)
    settings = Settings(
        home_lat=47.6205063, home_lon=-122.3492774, home_elevation_m=158.0, _env_file=None
    )
    for text in (repr(home), str(home), repr(settings), str(settings)):
        assert "47.62" not in text and "122.34" not in text
    assert settings.home == home


def test_greenbank_nws_area_is_the_public_grid() -> None:
    assert (GREENBANK_NWS.office, GREENBANK_NWS.grid_x, GREENBANK_NWS.grid_y) == ("SEW", 121, 92)
    assert GREENBANK_NWS.forecast_zone == "WAZ333"
