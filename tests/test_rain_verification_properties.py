"""TASK-0058 invariants for the rain Brier score."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from hypothesis import given
from hypothesis import strategies as st

from analytics.rain_verification import (
    MIN_WET,
    WET_MM,
    RainCell,
    RainPair,
    brier,
    climatology,
    not_scored,
    rain_pairs,
    rain_rows,
    rank_rain,
    score_rain,
    skill,
)
from analytics.verification import MIN_PAIRS, ForecastPoint, Observed

T0 = datetime(2026, 12, 1, tzinfo=UTC)
probabilities = st.floats(0, 1, allow_nan=False)
outcomes = st.integers(0, 1)


def made(rows: list[tuple[float, int]], lead: int = 24, source: str = "nws") -> list[RainPair]:
    return [
        RainPair(source, "m", lead, T0 + timedelta(hours=i), p, o) for i, (p, o) in enumerate(rows)
    ]


@given(st.lists(st.tuples(probabilities, outcomes), min_size=1, max_size=60))
def test_brier_is_between_zero_and_one(rows) -> None:
    assert 0 <= brier(made(rows)) <= 1


@given(st.lists(outcomes, min_size=1, max_size=60))
def test_perfect_scores_zero_and_the_base_rate_has_no_skill(os) -> None:
    assert brier(made([(float(o), o) for o in os])) == 0
    base = sum(os) / len(os)
    reference = climatology(os)
    guess = brier(made([(base, o) for o in os]))
    if reference > 0:
        assert abs(skill(guess, reference) or 0) < 1e-9
    else:
        assert skill(guess, reference) is None


def test_climatology_and_skill_by_hand() -> None:
    assert climatology([1, 0, 0, 0]) == 0.25 * 0.75
    assert climatology([0, 0]) == 0 and climatology([1, 1]) == 0
    assert skill(0.1, 0.2) == 0.5
    assert abs((skill(0.3, 0.2) or 0) - (-0.5)) < 1e-12
    assert abs(brier(made([(0.8, 1), (0.1, 0)])) - 0.025) < 1e-12


def test_pairs_need_a_lead_an_observation_a_pop_and_a_rain_report() -> None:
    hour = T0 + timedelta(hours=24)
    observed = {
        hour: Observed("KPAE", 5.0, WET_MM),
        hour + timedelta(hours=1): Observed("KPAE", 5.0, None),
        hour + timedelta(hours=2): Observed("KPAE", 5.0, 0.24),
    }
    forecasts = [
        ForecastPoint("nws", "g", T0, hour + timedelta(hours=1), 4.0, 30.0),  # no rain report
        ForecastPoint("nws", "g", T0 + timedelta(hours=1), hour + timedelta(hours=1), 4.0, 30.0),
        ForecastPoint("om", "x", T0, hour, 4.0, None),  # no PoP
        ForecastPoint("om", "y", T0 + timedelta(hours=5), hour, 4.0, 40.0),  # lead 19
        ForecastPoint("om", "z", T0 - timedelta(hours=4), hour + timedelta(hours=3), 4.0, 40.0),
        ForecastPoint("nws", "g", T0, hour + timedelta(seconds=30), 4.0, 120.0),
        ForecastPoint("nws", "g", T0 + timedelta(hours=2), hour + timedelta(hours=2), 4.0, -5.0),
    ]
    got = rain_pairs(forecasts, observed)
    assert got.skipped == 1
    assert [(p.source, p.model, p.lead_h, p.p, p.o) for p in got.pairs] == [
        ("nws", "g", 24, 1.0, 1),  # PoP clamps to 1; exactly 0.25 mm is wet
        ("nws", "g", 24, 0.0, 0),  # PoP clamps to 0; 0.24 mm is dry
    ]
    assert got.pairs[0].valid_at == hour + timedelta(seconds=30)


def test_cells_pend_without_pairs_or_wet_hours_and_rank_by_brier() -> None:
    wet = [(0.9, 1)] * MIN_WET + [(0.1, 0)] * (MIN_PAIRS - MIN_WET)
    cells = score_rain(
        made(wet, source="a")
        + made([(0.5, o) for _, o in wet], source="b")
        + made([(0.1, 0)] * (MIN_PAIRS + 5), source="c")
        + made(wet[:-1], source="d")
        + made(wet, 48, "a")
    )
    by = {(c.source, c.lead_h): c for c in cells}
    a, b, c, d = (by[(s, 24)] for s in "abcd")
    assert (a.rank, b.rank, c.rank, d.rank) == (1, 2, None, None)
    assert c.pending and c.wet == 0 and c.skill is None
    assert d.pending and d.n == MIN_PAIRS - 1 and d.wet == MIN_WET
    assert not a.pending and a.n == MIN_PAIRS and a.wet == MIN_WET
    assert a.brier == round(brier(made(wet)), 4) and a.skill is not None and a.skill > 0
    assert (a.source, a.model) == ("a", "m")
    assert by[("a", 48)].rank == 1
    assert RainCell("x", "m", 24, 0.1, 0.2, MIN_PAIRS, MIN_WET, None).pending is False
    tied = rank_rain(
        [
            RainCell("z", "m", 72, 0.1, 0.0, 30, 5, None),
            RainCell("y", "n", 72, 0.1, 0.0, 30, 5, None),
            RainCell("y", "m", 72, 0.1, 0.0, 30, 5, None),
        ]
    )
    assert [(t.source, t.model, t.rank) for t in tied] == [
        ("z", "m", 3),
        ("y", "n", 2),
        ("y", "m", 1),
    ]
    assert [(t.brier, t.skill, t.n, t.wet, t.lead_h) for t in tied][0] == (0.1, 0.0, 30, 5, 72)


def test_rounding_not_scored_and_rows() -> None:
    [cell] = score_rain(made([(1 / 3, 1), (0.0, 0), (0.0, 0)]))
    assert cell.brier == round((2 / 3) ** 2 / 3, 4)
    assert cell.skill == round(1 - ((2 / 3) ** 2 / 3) / (1 / 3 * 2 / 3), 3)
    points = [
        ForecastPoint("om", "b", T0, T0, 1.0, None),
        ForecastPoint("nws", "g", T0, T0, 1.0, None),
        ForecastPoint("nws", "g", T0, T0, 1.0, 20.0),
        ForecastPoint("om", "a", T0, T0, 1.0, None),
    ]
    assert not_scored(points) == [("om", "a"), ("om", "b")]
    assert rain_rows([RainCell("s", "m", 24, 0.1, None, 30, 4, None)]) == [
        {
            "source": "s",
            "model": "m",
            "lead_h": 24,
            "brier": 0.1,
            "skill": None,
            "n": 30,
            "wet": 4,
            "rank": None,
            "pending": False,
        }
    ]


def test_a_mid_range_pop_and_every_skipped_hour_count() -> None:
    hour = T0 + timedelta(hours=48)
    observed = {hour: Observed("KPAE", None, 0.0), hour + timedelta(hours=1): Observed("K", 1.0)}
    forecasts = [
        ForecastPoint("nws", "g", T0, hour, None, 30.0),
        ForecastPoint("nws", "g", T0 + timedelta(hours=1), hour + timedelta(hours=1), 1.0, 30.0),
        ForecastPoint("nws", "g", T0 + timedelta(hours=1), hour + timedelta(hours=1), 1.0, 60.0),
    ]
    got = rain_pairs(forecasts, observed)
    assert [p.p for p in got.pairs] == [0.3]
    assert got.skipped == 2


@given(
    st.lists(
        st.tuples(
            st.sampled_from([6, 24, 48, 72]),
            st.one_of(st.none(), st.floats(0, 100, allow_nan=False)),
            st.sampled_from(["missing", "unreported", "dry", "wet"]),
        ),
        max_size=40,
    )
)
def test_every_pop_hour_is_scored_or_skipped_never_both(rows) -> None:
    """TASK-0117: scored + skipped = PoP hours at a scored lead with an observed hour."""
    forecasts, observed = [], {}
    for i, (lead, pop, seen) in enumerate(rows):
        valid = T0 + timedelta(hours=i)
        forecasts.append(ForecastPoint("nws", "g", valid - timedelta(hours=lead), valid, 5.0, pop))
        if seen != "missing":
            mm = {"unreported": None, "dry": 0.0, "wet": 1.0}[seen]
            observed[valid] = Observed("KPAE", 5.0, mm)
    got = rain_pairs(forecasts, observed)
    eligible = [r for r in rows if r[0] != 6 and r[1] is not None and r[2] != "missing"]
    assert len(got.pairs) + got.skipped == len(eligible)
    assert got.skipped == sum(1 for r in eligible if r[2] == "unreported")
    assert sorted(p.o for p in got.pairs) == sorted(
        int(r[2] == "wet") for r in eligible if r[2] != "unreported"
    )
