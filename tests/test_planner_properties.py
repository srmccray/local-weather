"""TASK-0084 properties: windows keep every rule, are maximal, disjoint and long enough."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from hypothesis import given
from hypothesis import strategies as st

from forecasts.planner import (
    MAX_WINDOWS,
    RULES,
    Context,
    Span,
    TideTurn,
    blocker,
    daylight,
    dry,
    dry_day_before,
    failing,
    light_wind,
    mild,
    no_advisory,
    not_humid,
    planner_doc,
    rising_tide,
    windows,
    with_forecast_rain,
)
from forecasts.vintages import ForecastHour

T0 = datetime(2026, 6, 15, 12, tzinfo=UTC)
H = timedelta(hours=1)
MOW, PAINT, KAYAK = RULES


def hour(i: int = 0, **values: float | None) -> ForecastHour:
    base: dict[str, float | None] = {
        "temperature_c": 18.0,
        "humidity_pct": 60.0,
        "precip_probability_pct": 5.0,
        "precip_mm": 0.0,
        "wind_speed_ms": 2.0,
        "wind_gust_ms": 3.0,
    }
    return ForecastHour(T0 + i * H, **{**base, **values})


maybe = st.one_of(st.none(), st.floats(0, 100, allow_nan=False))
hour_values = st.fixed_dictionaries(
    {
        "temperature_c": st.one_of(st.none(), st.floats(0, 40, allow_nan=False)),
        "humidity_pct": maybe,
        "precip_probability_pct": maybe,
        "precip_mm": st.one_of(st.none(), st.sampled_from([0.0, 0.0, 0.0, 0.1, 1.0])),
        "wind_speed_ms": st.one_of(st.none(), st.floats(0, 10, allow_nan=False)),
        "wind_gust_ms": st.one_of(st.none(), st.floats(0, 14, allow_nan=False)),
    }
)
offsets = st.integers(0, 72)
spans = st.lists(st.tuples(offsets, st.integers(1, 16)), max_size=4)


@st.composite
def scenes(draw: st.DrawFn) -> tuple[list[ForecastHour], Context]:
    present = sorted(set(draw(st.lists(st.integers(0, 72), min_size=0, max_size=60))))
    hs = [ForecastHour(T0 + i * H, **draw(hour_values)) for i in present]
    light = tuple(Span(T0 + a * H, T0 + (a + n) * H) for a, n in draw(spans))
    sca = tuple(Span(T0 + a * H, T0 + (a + n) * H) for a, n in draw(spans))
    turns = tuple(TideTurn(T0 + a * H + timedelta(minutes=17), hi) for a, hi in
                  draw(st.lists(st.tuples(offsets, st.booleans()), max_size=8)))  # fmt: skip
    wet = tuple(T0 + (a - 24) * H for a in draw(st.lists(st.integers(0, 96), max_size=5)))
    return hs, Context(light, sca, turns, wet)


@given(scenes())
def test_windows_keep_rules_and_are_maximal(scene: tuple[list[ForecastHour], Context]) -> None:
    hs, ctx = scene
    by_time = {h.valid_at: h for h in hs}
    for activity in RULES:
        found = windows(hs, ctx, activity)
        for w in found:
            assert w.hours >= activity.min_hours and w.end - w.start == w.hours * H
            for k in range(w.hours):
                assert failing(by_time[w.start + k * H], ctx, activity) is None
            before, after = by_time.get(w.start - H), by_time.get(w.end)
            assert before is None or failing(before, ctx, activity) is not None
            if after is None:
                assert w.ends_because in (None, "forecast gap")
            else:
                assert w.ends_because == failing(after, ctx, activity) is not None
        for a, b in zip(found, found[1:], strict=False):
            assert a.end < b.start  # disjoint, with a failing or missing hour between


@given(scenes())
def test_planner_doc_caps_and_explains(scene: tuple[list[ForecastHour], Context]) -> None:
    hs, ctx = scene
    doc = planner_doc(hs, ctx, T0)
    for activity, entry in zip(RULES, doc["activities"], strict=True):
        assert entry["name"] == activity.name and entry["min_hours"] == activity.min_hours
        assert len(entry["windows"]) <= MAX_WINDOWS
        assert (entry["none_because"] is None) == (bool(entry["windows"]) or not hs or all(
            failing(h, with_forecast_rain(ctx, hs), activity) is None for h in hs))  # fmt: skip


def test_dry_bounds() -> None:
    ctx = Context()
    assert dry(hour(precip_probability_pct=19.9), ctx)
    assert not dry(hour(precip_probability_pct=20.0), ctx)
    assert not dry(hour(precip_mm=0.01), ctx)
    assert dry(hour(precip_probability_pct=None), ctx)
    assert dry(hour(precip_mm=None), ctx)
    assert not dry(hour(precip_probability_pct=None, precip_mm=None), ctx)


def test_paint_and_wind_bounds() -> None:
    ctx = Context()
    assert mild(hour(temperature_c=10.0), ctx) and mild(hour(temperature_c=32.0), ctx)
    assert not mild(hour(temperature_c=9.99), ctx) and not mild(hour(temperature_c=32.01), ctx)
    assert not mild(hour(temperature_c=None), ctx)
    assert not_humid(hour(humidity_pct=84.9), ctx)
    assert not not_humid(hour(humidity_pct=85.0), ctx)
    assert not not_humid(hour(humidity_pct=None), ctx)
    assert light_wind(hour(wind_speed_ms=4.5, wind_gust_ms=6.7), ctx)
    assert not light_wind(hour(wind_speed_ms=4.51), ctx)
    assert not light_wind(hour(wind_gust_ms=6.71), ctx)
    assert not light_wind(hour(wind_speed_ms=None), ctx)
    assert light_wind(hour(wind_speed_ms=4.5, wind_gust_ms=None), ctx)


def test_daylight_uses_the_middle_of_the_hour() -> None:
    ctx = Context(daylight=(Span(T0 + timedelta(minutes=30), T0 + H + timedelta(minutes=31)),))
    assert daylight(hour(0), ctx) and daylight(hour(1), ctx)
    assert not daylight(hour(-1), ctx)
    assert not daylight(hour(1), Context(daylight=(Span(T0, T0 + H + timedelta(minutes=30)),)))


def test_dry_day_before_edges() -> None:
    rain = T0
    ctx = Context(wet=(rain,))
    assert dry_day_before(hour(0), ctx)  # the wet hour itself is not "before"
    assert not dry_day_before(hour(1), ctx)
    assert not dry_day_before(hour(24), ctx)
    assert dry_day_before(hour(25), ctx)


def test_rising_tide() -> None:
    low, high = TideTurn(T0, False), TideTurn(T0 + 6 * H, True)
    rising = Context(tides=(low, high))
    assert rising_tide(hour(0), rising) and rising_tide(hour(5), rising)
    assert not rising_tide(hour(6), rising)  # past the high: unknown
    assert rising_tide(hour(-3), Context(tides=(high,)))  # before the first turn, heading up
    assert not rising_tide(hour(-3), Context(tides=(low,)))
    falling = Context(tides=(TideTurn(T0 - 6 * H, True), TideTurn(T0 + 6 * H, False)))
    assert not rising_tide(hour(0), falling)
    assert not rising_tide(hour(0), Context())
    # The turn at the middle of the hour counts as already past.
    at_mid = Context(tides=(TideTurn(T0 + timedelta(minutes=30), False), high))
    assert rising_tide(hour(0), at_mid)
    two = Context(tides=(TideTurn(T0 - 7 * H, False), TideTurn(T0 - H, True), high))
    assert not rising_tide(hour(0), two)


def test_advisory_overlap() -> None:
    ctx = Context(advisories=(Span(T0 + H, T0 + 3 * H),))
    assert no_advisory(hour(0), ctx) and no_advisory(hour(3), ctx)
    assert not no_advisory(hour(1), ctx) and not no_advisory(hour(2), ctx)
    part = Context(advisories=(Span(T0 + timedelta(minutes=59), T0 + 2 * H),))
    assert not no_advisory(hour(0), part)


def test_windows_runs_gaps_and_reasons() -> None:
    ctx = Context(daylight=(Span(T0 - 48 * H, T0 + 48 * H),))
    hs = [hour(i) for i in range(6)] + [hour(7), hour(8), hour(9, humidity_pct=90.0), hour(10)]
    found = windows(list(reversed(hs)), ctx, PAINT)
    assert [(w.start, w.hours, w.ends_because) for w in found] == [(T0, 6, "forecast gap")]
    found = windows(hs, ctx, MOW)
    assert [(w.start, w.hours, w.ends_because) for w in found] == [
        (T0, 6, "forecast gap"),
        (T0 + 7 * H, 4, None),
    ]
    assert windows([hour(0), hour(1, precip_mm=1.0), hour(2)], ctx, MOW) == []
    exact = windows([hour(0), hour(1), hour(2, precip_mm=1.0)], ctx, MOW)
    assert [(w.hours, w.end, w.ends_because) for w in exact] == [(2, T0 + 2 * H, "rain")]


def test_blocker_and_rain_context() -> None:
    hs = [hour(0, humidity_pct=90.0), hour(1, humidity_pct=90.0), hour(2, temperature_c=5.0)]
    ctx = Context(daylight=(Span(T0, T0 + 3 * H),))
    assert blocker(hs, ctx, PAINT) == "humidity"
    assert blocker([hour(0)], ctx, PAINT) is None
    assert blocker([hour(9)], ctx, PAINT) == "dark"
    rain = [hour(0, precip_mm=0.25), hour(1, precip_mm=0.24)]
    assert with_forecast_rain(Context(wet=(T0 - H,)), rain).wet == (T0 - H, T0)


def test_planner_doc_shape() -> None:
    light = (Span(T0 - H, T0 + 48 * H),)
    hs = [hour(i, humidity_pct=90.0 if i % 5 == 4 else 60.0) for i in range(-2, 30)]
    doc = planner_doc(hs, Context(daylight=light), T0 + timedelta(minutes=30))
    paint = doc["activities"][1]
    assert [a["name"] for a in doc["activities"]] == ["mow", "paint", "kayak"]
    assert [a["label"] for a in doc["activities"]] == ["Mowing", "Painting", "Kayaking"]
    assert paint["windows"][0] == {
        "start": T0.isoformat(),
        "end": (T0 + 4 * H).isoformat(),
        "hours": 4,
        "ends_because": "humidity",
    }
    assert len(paint["windows"]) == MAX_WINDOWS and paint["none_because"] is None
    assert doc["activities"][2]["none_because"] == "falling tide"
    assert doc["horizon"] == (T0 + 30 * H).isoformat()
    empty = planner_doc([], Context(), T0)
    assert empty["horizon"] is None and empty["activities"][0]["none_because"] is None
    # Rain forecast just before now still holds mowing back.
    wet = planner_doc([hour(-1, precip_mm=1.0), hour(0), hour(1)], Context(daylight=light), T0)
    assert wet["activities"][0]["windows"] == []
    assert wet["activities"][0]["none_because"] == "wet ground"
