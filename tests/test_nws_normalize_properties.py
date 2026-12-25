"""ADR-0009 properties for providers.nws_normalize."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

import pytest
from hypothesis import given
from hypothesis import strategies as st

from providers.nws_normalize import (
    COMPASS,
    compass_to_degrees,
    f_to_c,
    kmh_to_ms,
    ms_to_kmh,
    parse_alerts,
    parse_forecast,
    parse_observation,
    parse_point,
    parse_wind_speed,
    quantity,
    to_si,
    utc,
    zone_id,
)

finite = st.floats(min_value=-1e6, max_value=1e6, allow_nan=False)


@given(finite)
def test_kmh_ms_round_trip(kmh: float) -> None:
    assert ms_to_kmh(kmh_to_ms(kmh)) == pytest.approx(kmh, abs=1e-9)


@given(finite)
def test_quantity_converts_or_passes_through(value: float) -> None:
    assert quantity({"unitCode": "wmoUnit:km_h-1", "value": value}) == pytest.approx(value / 3.6)
    assert quantity({"unitCode": "wmoUnit:Pa", "value": value}) == pytest.approx(value / 100)
    assert quantity({"unitCode": "wmoUnit:degF", "value": value}) == pytest.approx(f_to_c(value))
    assert quantity({"unitCode": "wmoUnit:kt", "value": value}) == pytest.approx(value * 0.514444)
    for unit in ("degC", "m_s-1", "m", "mm", "percent", "degree_(angle)"):
        assert quantity({"unitCode": f"wmoUnit:{unit}", "value": value}) == value


def test_missing_stays_missing_and_zero_stays_zero() -> None:
    assert quantity(None) is None
    assert quantity({}) is None
    assert quantity({"unitCode": "wmoUnit:km_h-1", "value": None}) is None
    assert quantity({"unitCode": "wmoUnit:km_h-1", "value": 0}) == 0.0


def test_unknown_units_fail_loudly() -> None:
    with pytest.raises(ValueError, match="unsupported NWS unit"):
        to_si(1.0, "wmoUnit:furlong")


def test_fahrenheit_reference_points() -> None:
    assert f_to_c(32) == 0
    assert f_to_c(212) == 100
    assert f_to_c(-40) == -40


@given(st.sampled_from(COMPASS))
def test_compass_points_are_22_5_degrees_apart(direction: str) -> None:
    degrees = compass_to_degrees(direction)
    assert degrees == COMPASS.index(direction) * 22.5
    assert compass_to_degrees(direction.lower()) == degrees
    assert degrees is not None and 0 <= degrees < 360


def test_compass_edge_cases() -> None:
    assert compass_to_degrees("N") == 0
    assert compass_to_degrees("NNW") == 337.5
    assert compass_to_degrees(None) is None
    assert compass_to_degrees("") is None
    assert compass_to_degrees("Variable") is None


@given(st.integers(min_value=0, max_value=150), st.integers(min_value=0, max_value=150))
def test_wind_speed_ranges_use_the_upper_bound(low: int, high: int) -> None:
    assert parse_wind_speed(f"{low} to {high} mph") == pytest.approx(max(low, high) * 0.44704)
    assert parse_wind_speed(f"{high} km/h") == pytest.approx(high / 3.6)
    assert parse_wind_speed(f"{high} kt") == pytest.approx(high * 1852 / 3600)
    assert parse_wind_speed(f"{high} knots") == pytest.approx(high * 1852 / 3600)


def test_wind_speed_missing() -> None:
    assert parse_wind_speed(None) is None
    assert parse_wind_speed("") is None
    assert parse_wind_speed("calm") is None
    assert parse_wind_speed("0 mph") == 0.0
    assert parse_wind_speed("7.5 mph") == pytest.approx(7.5 * 0.44704)


# Real ISO-8601 offsets are whole minutes; sub-minute offsets do not round-trip.
offsets = st.integers(min_value=-14 * 60, max_value=14 * 60).map(
    lambda minutes: timezone(timedelta(minutes=minutes))
)


@given(st.datetimes(timezones=offsets))
def test_timestamps_become_utc(moment: datetime) -> None:
    parsed = utc(moment.isoformat())
    assert parsed is not None and parsed.tzinfo is UTC
    assert parsed == moment


def test_naive_and_missing_timestamps() -> None:
    assert utc(None) is None
    assert utc("") is None
    with pytest.raises(ValueError, match="without offset"):
        utc("2026-12-24T12:00:00")


def test_zone_id() -> None:
    assert zone_id("https://api.weather.gov/zones/forecast/WAZ333") == "WAZ333"
    assert zone_id("https://api.weather.gov/zones/forecast/WAZ333/") == "WAZ333"
    assert zone_id(None) == ""


def observation(**props: object) -> dict[str, object]:
    return {"properties": {"timestamp": "2026-12-24T13:35:00-08:00", **props}}


def test_observation_qc_flags_only_for_present_checked_values() -> None:
    obs = parse_observation(
        observation(
            temperature={"unitCode": "wmoUnit:degC", "value": 5, "qualityControl": "V"},
            dewpoint={"unitCode": "wmoUnit:degC", "value": 4, "qualityControl": "Z"},
            windGust={"unitCode": "wmoUnit:km_h-1", "value": None, "qualityControl": "V"},
            textDescription="",
        ),
        "X1",
    )
    assert obs.qc == {"temperature_c": "V"}
    assert (obs.source, obs.description, obs.temperature_c, obs.wind_gust_ms) == (
        "nws:X1",
        None,
        5.0,
        None,
    )
    assert obs.observed_at.isoformat() == "2026-12-24T21:35:00+00:00"


def test_observation_requires_a_timestamp() -> None:
    with pytest.raises(ValueError, match="missing required timestamp"):
        parse_observation({"properties": {}}, "X1")


def period(**overrides: object) -> dict[str, object]:
    base = {
        "startTime": "2026-12-24T16:00:00-08:00",
        "endTime": "2026-12-24T17:00:00-08:00",
        "temperature": 50,
        "temperatureUnit": "F",
        "windSpeed": "10 mph",
        "windDirection": "SW",
    }
    return {**base, **overrides}


def test_forecast_temperature_forms() -> None:
    payload = {
        "properties": {
            "updateTime": "2026-12-24T14:00:00-08:00",
            "periods": [
                period(),
                period(temperature=10, temperatureUnit="C"),
                period(temperature={"unitCode": "wmoUnit:degC", "value": 3.5}),
                period(temperature=None),
            ],
        }
    }
    temps = [p.temperature_c for p in parse_forecast(payload, "s")]
    assert temps == [pytest.approx(10.0), 10.0, 3.5, None]
    first = parse_forecast(payload, "s")[0]
    assert (
        first.issued_at is not None and first.issued_at.isoformat() == "2026-12-24T22:00:00+00:00"
    )
    assert (first.name, first.is_daytime, first.wind_dir_deg) == ("", False, 225.0)


def test_forecast_falls_back_to_generated_at_and_empty_periods() -> None:
    payload = {"properties": {"generatedAt": "2026-12-24T22:00:00+00:00"}}
    assert parse_forecast(payload, "s") == []


def test_alert_defaults() -> None:
    [alert] = parse_alerts({"features": [{"id": "urn:x", "properties": {}}]})
    assert (alert.id, alert.severity, alert.urgency, alert.certainty) == (
        "urn:x",
        "Unknown",
        "Unknown",
        "Unknown",
    )
    assert alert.zones == () and alert.expires is None and alert.source == "nws:alerts"
    assert parse_alerts({}) == []


def test_bare_and_missing_unit_codes() -> None:
    assert to_si(2.0, "degC") == 2.0
    with pytest.raises(ValueError, match="unsupported NWS unit: ''"):
        quantity({"value": 1})


def test_forecast_temperature_unit_defaults_to_fahrenheit() -> None:
    payload = {"properties": {"periods": [{**period(), "temperatureUnit": None}]}}
    no_unit = {k: v for k, v in period().items() if k != "temperatureUnit"}
    assert parse_forecast({"properties": {"periods": [no_unit]}}, "s")[0].temperature_c == (
        pytest.approx(10.0)
    )
    assert parse_forecast(payload, "s")[0].temperature_c == 50.0


def q(unit: str, value: float) -> dict[str, object]:
    return {"unitCode": f"wmoUnit:{unit}", "value": value}


def test_full_observation_maps_every_field() -> None:
    obs = parse_observation(
        observation(
            temperature=q("degC", 1),
            dewpoint=q("degC", 2),
            relativeHumidity=q("percent", 3),
            windSpeed=q("km_h-1", 36),
            windGust=q("km_h-1", 72),
            windDirection=q("degree_(angle)", 4),
            barometricPressure=q("Pa", 100500),
            seaLevelPressure=q("Pa", 100600),
            visibility=q("m", 5),
            precipitationLastHour=q("mm", 6),
            textDescription="Cloudy",
        ),
        "K0S9",
    )
    assert (obs.station, obs.description) == ("K0S9", "Cloudy")
    assert (obs.temperature_c, obs.dewpoint_c, obs.humidity_pct) == (1, 2, 3)
    assert (obs.wind_speed_ms, obs.wind_gust_ms, obs.wind_dir_deg) == (10, 20, 4)
    assert (obs.pressure_hpa, obs.sea_level_pressure_hpa) == (1005, 1006)
    assert (obs.visibility_m, obs.precip_last_hour_mm) == (5, 6)


def test_full_forecast_period_maps_every_field() -> None:
    payload = {
        "properties": {
            "generatedAt": "2026-12-24T22:00:00+00:00",
            "periods": [
                period(
                    name="Tonight",
                    isDaytime=True,
                    dewpoint=q("degC", 4),
                    relativeHumidity=q("percent", 90),
                    probabilityOfPrecipitation=q("percent", 40),
                    shortForecast="Rain",
                    detailedForecast="Rain likely.",
                )
            ],
        }
    }
    [p] = parse_forecast(payload, "nws:test")
    assert (p.source, p.name, p.is_daytime) == ("nws:test", "Tonight", True)
    assert p.issued_at is not None and p.issued_at.isoformat() == "2026-12-24T22:00:00+00:00"
    assert (p.start.isoformat(), p.end.isoformat()) == (
        "2026-12-25T00:00:00+00:00",
        "2026-12-25T01:00:00+00:00",
    )
    assert (p.dewpoint_c, p.humidity_pct, p.precip_probability_pct) == (4, 90, 40)
    assert p.wind_speed_ms == pytest.approx(4.4704)
    assert (p.short_forecast, p.detailed_forecast) == ("Rain", "Rain likely.")


def test_full_alert_maps_every_field() -> None:
    props = {
        "id": "urn:oid:1",
        "event": "Coastal Flood Advisory",
        "status": "Actual",
        "messageType": "Alert",
        "severity": "Minor",
        "urgency": "Expected",
        "certainty": "Likely",
        "headline": "H",
        "description": "D",
        "instruction": "I",
        "areaDesc": "Island",
        "affectedZones": ["https://api.weather.gov/zones/forecast/WAZ333"],
        "sent": "2026-12-24T01:00:00-08:00",
        "effective": "2026-12-24T02:00:00-08:00",
        "onset": "2026-12-24T03:00:00-08:00",
        "expires": "2026-12-24T04:00:00-08:00",
        "ends": "2026-12-24T05:00:00-08:00",
    }
    [a] = parse_alerts({"features": [{"id": "feature-id", "properties": props}]})
    assert (a.id, a.event, a.status, a.message_type) == (
        "urn:oid:1",
        "Coastal Flood Advisory",
        "Actual",
        "Alert",
    )
    assert (a.severity, a.urgency, a.certainty) == ("Minor", "Expected", "Likely")
    assert (a.headline, a.description, a.instruction, a.area) == ("H", "D", "I", "Island")
    assert a.zones == ("WAZ333",)
    hours = [t.hour for t in (a.sent, a.effective, a.onset, a.expires, a.ends) if t]
    assert hours == [9, 10, 11, 12, 13]


def test_missing_alert_text_fields_default_to_empty() -> None:
    [a] = parse_alerts({"features": [{"properties": {"event": None}}]})
    assert (a.id, a.event, a.status, a.message_type, a.area) == ("", "", "", "", "")
    assert (a.headline, a.description, a.instruction) == (None, None, None)


def test_missing_period_text_fields_default_to_empty() -> None:
    [p] = parse_forecast({"properties": {"periods": [period()]}}, "s")
    assert (p.short_forecast, p.detailed_forecast, p.issued_at) == ("", "", None)
    assert (p.dewpoint_c, p.humidity_pct, p.precip_probability_pct) == (None, None, None)


def test_points_payload_maps_to_the_grid() -> None:
    point = parse_point(
        {
            "properties": {
                "gridId": "SEW",
                "gridX": "121",
                "gridY": 92,
                "forecastZone": "https://api.weather.gov/zones/forecast/WAZ333",
                "county": "https://api.weather.gov/zones/county/WAC029",
                "fireWeatherZone": "https://api.weather.gov/zones/fire/WAZ653",
                "radarStation": "KATX",
                "timeZone": "America/Los_Angeles",
            }
        }
    )
    assert (point.office, point.grid_x, point.grid_y) == ("SEW", 121, 92)
    assert (point.forecast_zone, point.county_zone, point.fire_zone) == (
        "WAZ333",
        "WAC029",
        "WAZ653",
    )
    assert (point.radar, point.time_zone) == ("KATX", "America/Los_Angeles")
    bare = parse_point({"properties": {"gridId": "SEW", "gridX": 1, "gridY": 2}})
    assert (bare.forecast_zone, bare.radar, bare.time_zone) == ("", "", "")
