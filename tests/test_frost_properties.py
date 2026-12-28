"""TASK-0081 invariants for frost risk tonight (forecasts.frost)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from hypothesis import given
from hypothesis import strategies as st

from forecasts.frost import LEVELS, Frost, f_to_c, frost, frost_doc, hour_level, night
from forecasts.vintages import ForecastHour

T0 = datetime(2026, 12, 26, 2, tzinfo=UTC)
END = T0 + timedelta(hours=16)
maybe = lambda lo, hi: st.one_of(st.none(), st.floats(lo, hi, allow_nan=False))  # noqa: E731
hour_values = st.tuples(maybe(-15, 15), maybe(-20, 10), maybe(0, 100), maybe(0, 20))


def hours_of(values: list[tuple[float | None, ...]]) -> list[ForecastHour]:
    return [
        ForecastHour(T0 + timedelta(hours=i), temperature_c=t, dewpoint_c=d, sky_cover_pct=s,
                     wind_speed_ms=w)
        for i, (t, d, s, w) in enumerate(values)
    ]  # fmt: skip


@given(st.lists(hour_values, min_size=1, max_size=16), st.floats(0.1, 5))
def test_colder_never_lowers_the_level(values, drop) -> None:
    hs = hours_of(values)
    colder = [
        replace(h, temperature_c=None if h.temperature_c is None else h.temperature_c - drop)
        for h in hs
    ]
    assert LEVELS.index(frost(colder, T0, END).level) >= LEVELS.index(frost(hs, T0, END).level)


@given(st.lists(hour_values, min_size=1, max_size=16))
def test_cloud_and_wind_never_raise_it(values) -> None:
    hs = hours_of(values)
    rough = [replace(h, sky_cover_pct=100.0, wind_speed_ms=10.0) for h in hs]
    assert LEVELS.index(frost(rough, T0, END).level) <= LEVELS.index(frost(hs, T0, END).level)


@given(st.lists(hour_values, min_size=1, max_size=16))
def test_start_is_the_first_frost_hour_and_level_the_worst(values) -> None:
    hs = hours_of(values)
    f = frost(hs, T0, END)
    levels = [hour_level(h) for h in hs]
    assert f.level == LEVELS[max(levels)]
    if f.start is None:
        assert max(levels) == 0
    else:
        assert f.start == hs[next(i for i, v in enumerate(levels) if v > 0)].valid_at
    temps = [t for t, *_ in values if t is not None]
    assert f.low_c == (min(temps) if temps else None)


def h(t: float | None, sky: float | None = 10, wind: float | None = 1, dew: float | None = -2):
    return ForecastHour(T0, temperature_c=t, dewpoint_c=dew, sky_cover_pct=sky, wind_speed_ms=wind)


@pytest.mark.parametrize(
    ("hour", "level"),
    [
        (h(f_to_c(24)), 3), (h(f_to_c(24.1)), 2), (h(f_to_c(28)), 2), (h(f_to_c(28.1)), 1),
        (h(0.0, sky=100), 1), (h(0.01, sky=100), 0), (h(f_to_c(36)), 1), (h(f_to_c(36.1)), 0),
        (h(1.0, sky=30, wind=2.2), 1), (h(1.0, sky=30.1), 0), (h(1.0, wind=2.21), 0),
        (h(1.0, sky=None), 0), (h(1.0, wind=None), 0), (h(None), 0),
    ],
)  # fmt: skip
def test_levels_by_hand(hour: ForecastHour, level: int) -> None:
    assert hour_level(hour) == level


def test_white_and_window_edges() -> None:
    hs = [ForecastHour(T0 - timedelta(hours=1), temperature_c=-9.0),
          ForecastHour(T0, temperature_c=-1.0, dewpoint_c=0.0, sky_cover_pct=80, wind_speed_ms=3),
          ForecastHour(END, temperature_c=-9.0)]  # fmt: skip
    f = frost(hs, T0, END)
    assert (f.level, f.start, f.low_c, f.white, f.clear_calm) == ("light", T0, -1.0, True, False)
    assert frost([ForecastHour(T0, temperature_c=-1.0, dewpoint_c=0.1)], T0, END).white is False
    assert frost([ForecastHour(T0, temperature_c=-1.0)], T0, END).white is False
    empty = frost([], T0, END)
    assert (empty.level, empty.start, empty.low_c) == ("none", None, None)


def test_tonight_by_the_local_clock() -> None:
    la = ZoneInfo("America/Los_Angeles")
    evening = datetime(2026, 12, 26, 2, tzinfo=UTC)  # 18:00 PST
    assert night(evening, la) == (evening, datetime(2026, 12, 26, 18, tzinfo=UTC))
    late = datetime(2026, 12, 26, 12, tzinfo=UTC)  # 04:00 PST: the night in progress
    assert night(late, la) == (late, datetime(2026, 12, 26, 18, tzinfo=UTC))
    noon = datetime(2026, 12, 26, 20, tzinfo=UTC)  # 12:00 PST: tonight still to come
    assert night(noon, la) == (
        datetime(2026, 12, 27, 2, tzinfo=UTC),
        datetime(2026, 12, 27, 18, tzinfo=UTC),
    )
    ten = datetime(2026, 12, 26, 18, tzinfo=UTC)  # 10:00 PST exactly: the next night
    assert night(ten, la)[0] == datetime(2026, 12, 27, 2, tzinfo=UTC)
    assert night(late, la)[0].tzinfo == UTC


def test_absolute_thresholds_and_document() -> None:
    assert f_to_c(32) == 0 and f_to_c(212) == 100 and f_to_c(-40) == -40
    assert hour_level(h(-4.45)) == 3 and hour_level(h(-4.44)) == 2
    assert hour_level(h(-2.23)) == 2 and hour_level(h(-2.22)) == 1
    assert hour_level(h(2.22)) == 1 and hour_level(h(2.23)) == 0
    berlin = ZoneInfo("Europe/Berlin")
    at = datetime(2026, 12, 26, 12, tzinfo=UTC)  # 13:00 in Berlin: tonight is ahead
    start, end = night(at, berlin)
    assert (start, end) == (
        datetime(2026, 12, 26, 17, tzinfo=UTC),
        datetime(2026, 12, 27, 9, tzinfo=UTC),
    )
    assert night(datetime(2026, 12, 26, 20, tzinfo=UTC), berlin)[0] == datetime(
        2026, 12, 26, 20, tzinfo=UTC
    )
    f = frost([ForecastHour(T0, temperature_c=-1.04, sky_cover_pct=5, wind_speed_ms=0.5)], T0, END)
    assert frost_doc(f, T0, END) == {
        "level": "light", "start": T0.isoformat(), "low_c": -1.0, "clear_calm": True,
        "white": False, "night_start": T0.isoformat(), "night_end": END.isoformat(),
    }  # fmt: skip
    mild = frost(
        [ForecastHour(T0, temperature_c=5.26, sky_cover_pct=5, wind_speed_ms=0.5)], T0, END
    )
    assert mild == Frost("none", None, 5.26, False, False)
    assert frost_doc(mild, T0, END)["low_c"] == 5.3
    assert frost_doc(mild, T0, END)["start"] is None
    assert frost_doc(frost([], T0, END), T0, END)["low_c"] is None
