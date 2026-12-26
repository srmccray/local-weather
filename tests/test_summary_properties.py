"""ADR-0009 properties for forecasts.summary (TASK-0064)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

from hypothesis import given
from hypothesis import strategies as st

from forecasts.alerts import AlertRecord
from forecasts.summary import (
    GUST_MS,
    MAX_CLAUSES,
    PEAK_MM,
    TideMark,
    summarise,
    wet,
)
from forecasts.vintages import ForecastHour

NOW = datetime(2026, 12, 25, 18, 30, tzinfo=UTC)
maybe = lambda s: st.none() | s  # noqa: E731


@st.composite
def forecast(draw: st.DrawFn) -> list[ForecastHour]:
    n = draw(st.integers(0, 36))
    start = NOW - timedelta(hours=draw(st.integers(0, 3)))
    return [
        ForecastHour(
            start + timedelta(hours=i),
            temperature_c=draw(maybe(st.floats(-15, 35))),
            wind_gust_ms=draw(maybe(st.floats(0, 40))),
            precip_probability_pct=draw(maybe(st.floats(0, 100))),
            precip_mm=draw(maybe(st.floats(0, 20))),
        )
        for i in range(n)
    ]


def alert(event: str, ends_in_h: float | None) -> AlertRecord:
    return AlertRecord(
        id=event,
        event=event,
        status="Actual",
        message_type="Alert",
        severity="Moderate",
        urgency="Expected",
        certainty="Likely",
        headline=None,
        description=None,
        instruction=None,
        area="x",
        zones=(),
        references=(),
        sent=None,
        effective=None,
        onset=None,
        expires=None,
        ends=None if ends_in_h is None else NOW + timedelta(hours=ends_in_h),
    )


alerts = st.lists(
    st.builds(
        alert,
        st.sampled_from(
            [
                "Gale Warning",
                "Wind Advisory",
                "Coastal Flood Advisory",
                "Flood Watch",
                "Storm Warning",
            ]
        ),
        maybe(st.floats(-5, 30)),
    ),
    max_size=3,
)
tides = st.lists(
    st.builds(
        TideMark,
        st.integers(-120, 60 * 30).map(lambda m: NOW + timedelta(minutes=m)),
        st.floats(-1, 4),
        st.booleans(),
    ),
    max_size=6,
)


@given(forecast(), alerts, tides)
def test_at_most_three_and_never_in_the_past(
    hours: list[ForecastHour], active: list[AlertRecord], marks: list[TideMark]
) -> None:
    clauses = summarise(hours, active, marks, NOW)
    assert 1 <= len(clauses) <= MAX_CLAUSES
    for c in clauses:
        assert c.at is None or c.at >= NOW
        assert c.at is None or c.at < NOW + timedelta(hours=24)
    assert len({c.kind for c in clauses}) == len(clauses)


@given(forecast(), alerts, tides)
def test_an_active_warning_is_always_first(
    hours: list[ForecastHour], active: list[AlertRecord], marks: list[TideMark]
) -> None:
    clauses = summarise(hours, active, marks, NOW)
    live = [a for a in active if a.event.endswith("Warning") and (a.ends is None or a.ends > NOW)]
    if live:
        assert clauses[0].kind == "warning"
        assert clauses[0].value == live[0].event
    else:
        assert all(c.kind != "warning" for c in clauses)


@given(forecast())
def test_a_dry_forecast_never_mentions_rain(hours: list[ForecastHour]) -> None:
    dry = [
        ForecastHour(h.valid_at, temperature_c=h.temperature_c, wind_gust_ms=h.wind_gust_ms)
        for h in hours
    ]
    clauses = summarise(dry, [], [], NOW)
    assert not any(c.kind.startswith("rain") for c in clauses)
    window = [h for h in dry if h.valid_at + timedelta(hours=1) > NOW]
    gusty = any(
        (h.wind_gust_ms or 0) >= GUST_MS for h in window if h.valid_at < NOW + timedelta(hours=24)
    )
    # With no alerts, nothing outranks "dry", so it is there exactly when it is calm.
    assert any(c.kind == "dry" for c in clauses) is not gusty


@given(forecast())
def test_rain_clauses_match_the_hours(hours: list[ForecastHour]) -> None:
    clauses = {c.kind: c for c in summarise(hours, [], [], NOW)}
    window = [
        h
        for h in hours
        if h.valid_at + timedelta(hours=1) > NOW and h.valid_at < NOW + timedelta(hours=24)
    ]
    if not window:
        assert set(clauses) <= {"dry"}
        return
    if wet(window[0]):
        assert "rain_end" in clauses and "rain_start" not in clauses
    elif any(wet(h) for h in window):
        assert clauses["rain_start"].at == max(next(h for h in window if wet(h)).valid_at, NOW)
    else:
        assert "rain_start" not in clauses and "rain_end" not in clauses
    if "rain_peak" in clauses:
        assert (clauses["rain_peak"].value or 0) >= PEAK_MM


def test_thresholds_are_inclusive() -> None:
    base = [ForecastHour(NOW + timedelta(hours=i), temperature_c=5.0) for i in range(24)]
    edge = [*base]
    edge[3] = ForecastHour(
        edge[3].valid_at, temperature_c=0.0, wind_gust_ms=GUST_MS, precip_mm=0.25
    )
    kinds = [c.kind for c in summarise(edge, [], [], NOW)]
    assert kinds == ["rain_start", "gust", "freeze"]
    swing = [
        ForecastHour(NOW + timedelta(hours=i), temperature_c=t) for i, t in enumerate([2.0, 10.3])
    ]
    assert [(c.kind, c.at, c.value) for c in summarise(swing, [], [], NOW)] == [
        ("dry", None, None),
        ("swing", None, 8.3),
    ]
    at_peak = [
        ForecastHour(NOW, precip_mm=0.0),
        ForecastHour(NOW + timedelta(hours=1), precip_mm=2.0),
    ]
    assert [c.kind for c in summarise(at_peak, [], [], NOW)] == ["rain_start", "rain_peak"]
    small = [
        ForecastHour(NOW + timedelta(hours=i), temperature_c=t) for i, t in enumerate([2.0, 10.2])
    ]
    assert [c.kind for c in summarise(small, [], [], NOW)] == ["dry"]


def test_examples_pin_times_values_and_alert_ends() -> None:
    hour = lambda i, **v: ForecastHour(NOW + timedelta(hours=i), **v)  # noqa: E731
    # Raining now until 03:30 local-hour slot; peak and end are reported at their hours.
    wet_hours = [hour(i, precip_mm=3.0 if i == 2 else 1.0) for i in range(4)]
    clauses = summarise(
        [*wet_hours, hour(4, precip_mm=0.0), hour(5, temperature_c=0.0)], [], [], NOW
    )
    assert [(c.kind, c.at, c.value) for c in clauses] == [
        ("rain_end", NOW + timedelta(hours=4), None),
        ("rain_peak", NOW + timedelta(hours=2), 3.0),
        ("freeze", NOW + timedelta(hours=5), 0.0),
    ]
    # Raining all day: no end time. The current hour's slot reports "now", not its start.
    always = summarise([hour(i - 0.5, precip_probability_pct=90.0) for i in range(24)], [], [], NOW)
    assert always[0].kind == "rain_end" and always[0].at is None
    # A 0 °C hour is the low even among warmer ones.
    cold = summarise([hour(1, temperature_c=4.0), hour(2, temperature_c=0.0)], [], [], NOW)
    assert ("freeze", NOW + timedelta(hours=2)) in [(c.kind, c.at) for c in cold]
    # A coastal flood advisory carries its event and end; expiry alone keeps an alert live.
    flood = alert("Coastal Flood Advisory", 6)
    gale = replace(alert("Gale Warning", None), expires=NOW + timedelta(hours=2))
    stale = replace(alert("Storm Warning", None), expires=NOW - timedelta(minutes=1))
    got = summarise([], [stale, flood, gale], [], NOW)
    assert [(c.kind, c.value, c.until) for c in got[:2]] == [
        ("warning", "Gale Warning", NOW + timedelta(hours=2)),
        ("coastal_flood", "Coastal Flood Advisory", NOW + timedelta(hours=6)),
    ]
    # A PoP of exactly 40% is wet; 39.9% is not, and a missing PoP is dry.
    assert (
        summarise([hour(0), hour(1, precip_probability_pct=40.0)], [], [], NOW)[0].kind
        == "rain_start"
    )
    assert summarise([hour(0), hour(1, precip_probability_pct=39.9)], [], [], NOW)[0].kind == "dry"
    assert summarise([hour(1, precip_probability_pct=None)], [], [], NOW)[0].kind == "dry"
