"""TASK-0057 invariants for forecast verification (a non-Pacific zone, so local days matter)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from hypothesis import given
from hypothesis import strategies as st

from almanac.rollups import Sample
from analytics.verification import (
    LEADS,
    MIN_PAIRS,
    Cell,
    ForecastPoint,
    Observed,
    Pair,
    days_with_pairs,
    document,
    observed_by_hour,
    pairs,
    points,
    rank,
    score,
)
from forecasts.vintages import ForecastHour, Vintage

ZONE = ZoneInfo("Asia/Tokyo")
T0 = datetime(2026, 12, 1, tzinfo=UTC)
errors = st.lists(st.floats(-15, 15, allow_nan=False), min_size=1, max_size=60)


def made(errs: list[float], lead: int = 24, source: str = "nws") -> list[Pair]:
    return [
        Pair(source, "m", lead, T0 + timedelta(hours=i), 5.0 + e, 5.0, "KPAE")
        for i, e in enumerate(errs)
    ]


@given(errors)
def test_mae_is_at_least_the_size_of_bias(errs: list[float]) -> None:
    [cell] = score(made(errs))
    assert cell.mae_c + 0.01 >= abs(cell.bias_c)
    assert cell.n == len(errs)


@given(errors, st.floats(-5, 5, allow_nan=False))
def test_a_constant_shift_moves_bias_only(errs: list[float], c: float) -> None:
    [before] = score(made(errs))
    [after] = score(made([e + c for e in errs]))
    assert abs(after.bias_c - (before.bias_c + c)) <= 0.011
    assert after.n == before.n


hours_ahead = st.integers(0, 100)


@given(st.lists(st.tuples(hours_ahead, hours_ahead, st.floats(-5, 25)), max_size=40))
def test_pairs_keep_the_valid_hour_and_scored_leads(rows) -> None:
    observed = {T0 + timedelta(hours=h): Observed("KPAE", 4.0) for h in range(0, 200, 3)}
    forecasts = [
        ForecastPoint("nws", "g", T0 + timedelta(hours=i), T0 + timedelta(hours=i + lead), t)
        for i, lead, t in rows
    ]
    for p in pairs(forecasts, observed):
        assert p.lead_h in LEADS
        assert p.valid_at.replace(minute=0) in observed
        assert p.observed_c == observed[p.valid_at.replace(minute=0)].temperature_c


def test_matching_rounds_leads_and_skips_missing_values() -> None:
    observed = {T0 + timedelta(hours=24): Observed("KNUW", 3.0)}
    near = ForecastPoint("nws", "g", T0 + timedelta(minutes=20), T0 + timedelta(hours=24), 4.0)
    late = ForecastPoint("nws", "g", T0 - timedelta(minutes=40), T0 + timedelta(hours=24), 4.0)
    blank = ForecastPoint("nws", "g", T0, T0 + timedelta(hours=24), None)
    unseen = ForecastPoint("nws", "g", T0 + timedelta(hours=1), T0 + timedelta(hours=25), 4.0)
    # 23 h 40 min rounds to 24; 24 h 40 min rounds to 25 and is not scored.
    assert [p.lead_h for p in pairs([near, late, blank, unseen], observed)] == [24]
    [p] = pairs([near], observed)
    assert (p.forecast_c, p.observed_c, p.station) == (4.0, 3.0, "KNUW")


def test_observations_use_each_local_days_chosen_station() -> None:
    # Tokyo's day 2026-12-02 runs 15:00 UTC Dec 1 to 15:00 UTC Dec 2.
    start = datetime(2026, 12, 1, 15, tzinfo=UTC)
    full = [Sample(start + timedelta(hours=h, minutes=50), 10.0 + h) for h in range(20)]
    thin = [Sample(start + timedelta(hours=h, minutes=10), 0.0) for h in range(5)]
    blank = [Sample(start + timedelta(hours=21, minutes=5), None)]
    got = observed_by_hour({"KPAE": full + blank, "K0S9": thin}, ZONE)
    # K0S9 is preferred but has 5 hours; KPAE has 18+ (counting the blank report's hour).
    assert {o.station for o in got.values()} == {"KPAE"}
    assert got[start] == Observed("KPAE", 10.0)
    assert got[start + timedelta(hours=19)] == Observed("KPAE", 29.0)
    assert start + timedelta(hours=21) not in got
    assert len(got) == 20
    # The last report in an hour wins.
    two = [Sample(start, 1.0), Sample(start + timedelta(minutes=30), 2.0)]
    assert observed_by_hour({"K0S9": two}, ZONE)[start] == Observed("K0S9", 2.0)
    assert observed_by_hour({"K0S9": []}, ZONE) == {}


def test_ranking_needs_min_pairs_and_orders_by_mae() -> None:
    cells = score(
        made([1.0] * MIN_PAIRS, source="a")
        + made([0.5] * MIN_PAIRS, source="b")
        + made([0.1] * (MIN_PAIRS - 1), source="c")
        + made([2.0] * MIN_PAIRS, 48, "a")
    )
    by = {(c.source, c.lead_h): c for c in cells}
    assert (by[("b", 24)].rank, by[("a", 24)].rank, by[("c", 24)].rank) == (1, 2, None)
    assert by[("c", 24)].pending and not by[("a", 24)].pending
    assert by[("a", 48)].rank == 1
    assert by[("a", 24)].mae_c == 1.0 and by[("a", 24)].bias_c == 1.0
    # Ties break by source, then model.
    tied = rank([Cell("z", "m", 24, 1.0, 0, 30, None), Cell("y", "m", 24, 1.0, 0, 30, None)])
    assert [c.rank for c in tied] == [2, 1]
    tied_model = rank([Cell("y", "n", 72, 1.0, 0, 30, None), Cell("y", "m", 72, 1.0, 0, 30, None)])
    assert [c.rank for c in tied_model] == [2, 1]
    assert Cell("a", "m", 24, 0, 0, MIN_PAIRS, None).pending is False


def test_rounding_and_days_with_pairs() -> None:
    [cell] = score(made([1.0, 1.0, 0.0]))
    assert (cell.mae_c, cell.bias_c) == (0.67, 0.67)
    [neg] = score(made([-1.0, -1.0, 0.0]))
    assert (neg.mae_c, neg.bias_c) == (0.67, -0.67)
    # 14:00 and 15:00 UTC fall on different Tokyo days.
    two_days = [
        Pair("a", "m", 24, datetime(2026, 12, 1, 14, tzinfo=UTC), 1, 1, "K"),
        Pair("a", "m", 24, datetime(2026, 12, 1, 15, tzinfo=UTC), 1, 1, "K"),
    ]
    assert days_with_pairs(two_days, ZONE) == 2
    assert days_with_pairs(two_days, ZoneInfo("UTC")) == 1


def test_points_and_document() -> None:
    v = Vintage("nws", "g", T0, T0, (ForecastHour(T0 + timedelta(hours=1), 3.0),))
    assert points([v]) == [ForecastPoint("nws", "g", T0, T0 + timedelta(hours=1), 3.0)]
    cell = Cell("nws", "g", 24, 1.0, -0.5, 30, 1)
    doc = document([cell], (date(2026, 9, 1), date(2026, 12, 1)), 12, ["KPAE", "K0S9"])
    assert doc["rain"] == [] and doc["rain_not_scored"] == [] and doc["rain_skipped_hours"] == 0
    rain_doc = document(
        [], (date(2026, 9, 1), date(2026, 12, 1)), 0, [], [{"brier": 0.1}], [("om", "x")], 4
    )
    assert rain_doc["rain"] == [{"brier": 0.1}]
    assert rain_doc["rain_not_scored"] == [{"source": "om", "model": "x"}]
    assert rain_doc["rain_skipped_hours"] == 4
    del doc["rain"], doc["rain_not_scored"], doc["rain_skipped_hours"]
    assert doc == {
        "window": {"start": date(2026, 9, 1), "end": date(2026, 12, 1), "days_with_pairs": 12},
        "stations": ["K0S9", "KPAE"],
        "min_pairs": MIN_PAIRS,
        "temperature": [
            {
                "source": "nws",
                "model": "g",
                "lead_h": 24,
                "mae_c": 1.0,
                "bias_c": -0.5,
                "n": 30,
                "rank": 1,
                "pending": False,
            }
        ],
    }


def test_every_field_survives_pairing_and_scoring() -> None:
    hour = T0 + timedelta(hours=48)
    observed = {hour: Observed("KNUW", 3.0)}
    skipped = ForecastPoint("om", "gfs", T0, hour + timedelta(hours=1), 9.0)
    # Seconds and microseconds still land in the observed hour.
    odd = hour + timedelta(minutes=0, seconds=30, microseconds=5)
    kept = ForecastPoint("om", "gfs", T0, odd, 4.0)
    [p] = pairs([skipped, kept], observed)
    assert (p.source, p.model, p.lead_h, p.valid_at) == ("om", "gfs", 48, odd)
    [cell] = score([p])
    assert (cell.source, cell.model, cell.lead_h, cell.n) == ("om", "gfs", 48, 1)
    [ranked] = rank([Cell("om", "gfs", 48, 1.0, 1.0, MIN_PAIRS, None)])
    assert (ranked.source, ranked.model, ranked.rank) == ("om", "gfs", 1)
    reports = {"K0S9": [Sample(hour + timedelta(seconds=40, microseconds=9), 2.0)]}
    assert list(observed_by_hour(reports, ZONE)) == [hour]


def test_each_local_day_picks_its_own_station() -> None:
    # Tokyo day Dec 2 (15:00 UTC Dec 1 - 15:00 UTC Dec 2): K0S9 full, KPAE thin.
    # Tokyo day Dec 3: KPAE full, K0S9 thin. A single pick over both would choose one.
    d2 = datetime(2026, 12, 1, 15, tzinfo=UTC)
    d3 = d2 + timedelta(days=1)
    k0s9 = [Sample(d2 + timedelta(hours=h, minutes=50), 1.0) for h in range(20)]
    k0s9 += [Sample(d3 + timedelta(hours=h, minutes=50), 1.0) for h in range(3)]
    kpae = [Sample(d2 + timedelta(hours=h, minutes=20), 9.0) for h in range(3)]
    kpae += [Sample(d3 + timedelta(hours=h, minutes=20), 9.0) for h in range(20)]
    got = observed_by_hour({"K0S9": k0s9, "KPAE": kpae}, ZONE)
    assert got[d2].station == "K0S9" and got[d3].station == "KPAE"
    assert got[d2 + timedelta(hours=2)].station == "K0S9"
    assert got[d3 + timedelta(hours=2)].station == "KPAE"


def test_rain_rides_along_and_rain_only_hours_are_kept() -> None:
    v = Vintage("nws", "g", T0, T0, (ForecastHour(T0, 3.0, precip_probability_pct=40.0),))
    assert points(v_ for v_ in [v])[0].precip_probability_pct == 40.0
    start = datetime(2026, 12, 1, 15, tzinfo=UTC)
    reports = {
        "KPAE": [
            Sample(start, 4.0, precip_mm=0.5),
            Sample(start + timedelta(hours=1), None, precip_mm=1.0),
        ]
    }
    got = observed_by_hour(reports, ZONE)
    assert got[start] == Observed("KPAE", 4.0, 0.5)
    assert got[start + timedelta(hours=1)] == Observed("KPAE", None, 1.0)
    # A rain-only hour is skipped for temperature, and later points still pair.
    rain_only = ForecastPoint(
        "nws", "g", start - timedelta(hours=23), start + timedelta(hours=1), 5.0
    )
    ok = ForecastPoint("nws", "g", start - timedelta(hours=24), start, 5.0)
    assert [p.valid_at for p in pairs([rain_only, ok], got)] == [start]
