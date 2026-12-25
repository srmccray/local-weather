"""ADR-0009 properties for core.location (ADR-0021)."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from core.location import (
    GREENBANK_NWS,
    PUBLIC_LABEL,
    TOWN_LAT,
    TOWN_LON,
    TOWN_POINT,
    HomeLocation,
    read_model_location,
    validate_latitude,
    validate_longitude,
)
from core.settings import Settings

lats = st.floats(min_value=-90, max_value=90, allow_nan=False)
lons = st.floats(min_value=-180, max_value=180, allow_nan=False)


@given(lats, lons)
def test_read_models_always_use_the_fixed_town_point(lat: float, lon: float) -> None:
    point = read_model_location(HomeLocation(lat, lon))
    assert point == TOWN_POINT
    assert (point.label, point.latitude, point.longitude) == (PUBLIC_LABEL, TOWN_LAT, TOWN_LON)
    assert (TOWN_LAT, TOWN_LON) == (48.09, -122.58)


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
