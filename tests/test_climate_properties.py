"""Properties of departures and Coupeville records (TASK-0026)."""

from __future__ import annotations

from datetime import date

from hypothesis import given
from hypothesis import strategies as st

from almanac.climate import (
    MIN_YEARS,
    Record,
    Records,
    beats,
    departure,
    records,
    today_doc,
    whole_f,
)
from almanac.history import OBSERVED, DailyNormal, DailyRecord, f_to_c

temps = st.floats(-40, 50, allow_nan=False)


@given(temps, temps)
def test_departure_sign_matches_the_comparison(observed: float, normal: float) -> None:
    d = departure(observed, normal)
    assert d is not None
    if round(observed - normal, 2) == 0:
        assert d == 0
    else:
        assert (d > 0) == (observed > normal)


def test_departure_needs_both() -> None:
    assert departure(None, 5.0) is None and departure(5.0, None) is None
    assert departure(f_to_c(52), f_to_c(46)) == round(f_to_c(52) - f_to_c(46), 2)


def row(year: int, tmax_f: float | None, tmin_f: float | None) -> DailyRecord:
    def c(f: float | None) -> float | None:
        return None if f is None else f_to_c(f)

    return DailyRecord(
        "acis-coupeville", "USC00451783", date(year, 12, 24), OBSERVED, c(tmax_f), c(tmin_f)
    )


years = st.lists(
    st.tuples(st.integers(-10, 80), st.integers(-30, 50)), min_size=MIN_YEARS, max_size=80
)


@given(years)
def test_record_high_bounds_every_value_and_names_a_holding_year(
    values: list[tuple[int, int]],
) -> None:
    rows = [row(1900 + i, h, low) for i, (h, low) in enumerate(values)]
    recs = records(rows)
    assert recs is not None
    assert all(whole_f(recs.high.value_c) >= h for h, _ in values)
    assert all(whole_f(recs.low.value_c) <= low for _, low in values)
    holders = [1900 + i for i, (h, _) in enumerate(values) if h == max(v for v, _ in values)]
    assert recs.high.year == max(holders) and recs.high.tied == (len(holders) > 1)
    lows = [1900 + i for i, (_, low) in enumerate(values) if low == min(v for _, v in values)]
    assert recs.low.year == max(lows) and recs.low.tied == (len(lows) > 1)
    assert (recs.first_year, recs.last_year, recs.years) == (1900, 1899 + len(values), len(values))


def test_records_need_thirty_years_of_each() -> None:
    assert records([row(1900 + i, 40, 30) for i in range(MIN_YEARS - 1)]) is None
    enough = [row(1900 + i, 40, 30) for i in range(MIN_YEARS)]
    assert records(enough) is not None
    no_lows = [row(1900 + i, 40, None) for i in range(MIN_YEARS)]
    assert records(no_lows) is None
    gappy = [*enough[:-1], row(1990, None, 30)]
    assert records(gappy) is None


RECS = Records(Record(f_to_c(55), 1934, False), Record(f_to_c(12), 1990, False), 1895, 2020, 120)


@given(temps)
def test_beats_only_above_the_record_in_whole_f(tmax: float) -> None:
    result = beats(tmax, None, RECS)
    assert (result == "high") == (whole_f(tmax) > 55)


def exact(f: float) -> float:
    return (f - 32) * 5 / 9


def test_beats_boundaries() -> None:
    assert beats(exact(55.4), None, RECS) is None
    assert beats(exact(55.5), None, RECS) == "high"
    assert beats(None, exact(11.5), RECS) is None  # rounds to 12, a tie is not a record
    assert beats(None, exact(11.4), RECS) == "low"
    assert beats(f_to_c(60), f_to_c(0), RECS) == "high"
    assert beats(f_to_c(60), None, None) is None
    assert beats(None, None, RECS) is None
    assert whole_f(f_to_c(54.5)) == 55 and whole_f(-17.5) == 1 and whole_f(-17.78) == 0


def test_today_doc() -> None:
    rows = [row(1931 + i, 40 + i % 13, 20 + i % 11) for i in range(40)]
    normal = DailyNormal("USC00451783", 12, 24, f_to_c(46), f_to_c(36), 5.0)
    today = DailyRecord(
        "nws-observed", "KNUW", date(2026, 12, 24), OBSERVED, f_to_c(70), f_to_c(30), hours=6
    )
    doc = today_doc(date(2026, 12, 24), rows, normal, today)
    assert doc["station"] == {"id": "USC00451783", "name": "Coupeville", "period": "1931–1970"}
    assert doc["normal"] == {"tmax_c": f_to_c(46), "tmin_c": f_to_c(36), "precip_mm": 5.0}
    # Today is partial until evening but still compares "so far" (TASK-0050).
    assert doc["observed"] == {
        "tmax_c": f_to_c(70),
        "tmin_c": f_to_c(30),
        "station": "KNUW",
        "hours": 6,
    }
    assert doc["departure_high_c"] == departure(f_to_c(70), f_to_c(46))
    assert doc["departure_low_c"] == departure(f_to_c(30), f_to_c(36))
    assert doc["new_record"] == "high"
    assert doc["records"]["years"] == 40 and set(doc["records"]["high"]) == {
        "value_c",
        "year",
        "tied",
    }
    empty = today_doc(date(2026, 12, 24), [], None, None)
    assert empty["records"] is None and empty["station"]["period"] is None
    assert empty["normal"] == {"tmax_c": None, "tmin_c": None, "precip_mm": None}
    assert empty["departure_high_c"] is None and empty["new_record"] is None
