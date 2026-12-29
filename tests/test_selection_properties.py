"""TASK-0118 invariants for choosing the forecast source (ADR-0035)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from hypothesis import given
from hypothesis import strategies as st

from analytics.selection import (
    BEST,
    BIAS_CAP,
    BIAS_MIN,
    EXCLUDED,
    MARGIN,
    MIN_DAYS,
    NOTHING_FRESH,
    NOTHING_RANKED,
    Newest,
    Score,
    eligible,
    fresh,
    scores_from,
    select,
    shift,
)
from forecasts.selection import FALLBACK, RAIN_CHANCE, TEMPERATURE, VARIABLES

NOW = datetime(2027, 1, 20, 3, tzinfo=UTC)
MODELS = [
    ("nws", "gridpoint"),
    ("open-meteo", "ecmwf_ifs025"),
    ("open-meteo", "gfs_hrrr"),
    ("open-meteo", "gem_hrdps_continental"),
    ("open-meteo", "best_match"),
]
GOOD = Newest(NOW - timedelta(hours=2), NOW + timedelta(hours=60))
STALE = Newest(NOW - timedelta(hours=13), NOW + timedelta(hours=60))

score_lists = st.lists(
    st.builds(
        lambda m, v, r, b: Score(*m, v, r, b),
        st.sampled_from(MODELS),
        st.floats(0, 5, allow_nan=False),
        st.booleans(),
        st.floats(-4, 4, allow_nan=False),
    ),
    max_size=6,
    unique_by=lambda s: (s.source, s.model),
)
newest_maps = st.dictionaries(st.sampled_from(MODELS), st.sampled_from([GOOD, STALE]))
incumbents = st.one_of(st.none(), st.sampled_from(MODELS))


@given(st.sampled_from(VARIABLES), score_lists, st.integers(0, 90), newest_maps, incumbents)
def test_the_choice_is_an_eligible_candidate_or_the_fallback(
    variable, scores, days, newest, incumbent
) -> None:
    choice = select(variable, scores, days, newest, incumbent, NOW)
    ready = eligible(scores, newest, NOW)
    assert choice.key not in EXCLUDED
    assert choice.variable == variable
    if days < MIN_DAYS or not ready:
        assert (choice.key, choice.bias_c, choice.fallback) == (FALLBACK, 0.0, True)
        assert choice.reason != BEST
    else:
        assert choice.key in {(s.source, s.model) for s in ready}
        assert choice.reason == BEST and not choice.fallback


@given(st.sampled_from(VARIABLES), score_lists, newest_maps, incumbents)
def test_an_incumbent_is_replaced_only_by_the_margin(variable, scores, newest, incumbent) -> None:
    choice = select(variable, scores, MIN_DAYS, newest, incumbent, NOW)
    assert choice.variable == variable
    ready = eligible(scores, newest, NOW)
    if not ready:
        return
    best = ready[0]
    held = next((s for s in ready if (s.source, s.model) == incumbent), None)
    if held is not None and round(held.value - best.value, 6) < MARGIN[variable]:
        assert choice.key == incumbent
    else:
        assert choice.key == (best.source, best.model)
    # Whatever is chosen is never worse than the best by the margin or more.
    picked = next(s for s in ready if (s.source, s.model) == choice.key)
    assert round(picked.value - best.value, 6) < MARGIN[variable] or picked == best


@given(st.floats(-10, 10, allow_nan=False))
def test_the_bias_is_zero_or_within_bounds_with_the_cells_sign(bias: float) -> None:
    got = shift(TEMPERATURE, bias)
    if abs(bias) < BIAS_MIN:
        assert got == 0.0
    else:
        assert BIAS_MIN - 0.005 <= abs(got) <= BIAS_CAP
        assert (got > 0) == (bias > 0)
    assert shift(RAIN_CHANCE, bias) == 0.0


def test_bias_edges() -> None:
    assert shift(TEMPERATURE, 0.29) == 0.0
    assert shift(TEMPERATURE, 0.3) == 0.3
    assert shift(TEMPERATURE, -0.3) == -0.3
    assert shift(TEMPERATURE, 2.5) == 2.0
    assert shift(TEMPERATURE, -2.5) == -2.0
    assert shift(TEMPERATURE, 1.234) == 1.23


def test_fresh_needs_a_recent_issue_that_covers_two_days() -> None:
    assert fresh(Newest(NOW - timedelta(hours=12), NOW + timedelta(hours=48)), NOW)
    assert not fresh(Newest(NOW - timedelta(hours=12, seconds=1), NOW + timedelta(hours=60)), NOW)
    assert not fresh(Newest(NOW, NOW + timedelta(hours=47)), NOW)
    assert not fresh(None, NOW)


def test_the_reasons() -> None:
    nws, ecmwf = MODELS[0], MODELS[1]
    good = {nws: GOOD, ecmwf: GOOD}
    ranked = [Score(*nws, 1.0, True, 0.5), Score(*ecmwf, 0.6, True, 0.6)]
    assert select(TEMPERATURE, ranked, 3, good, None, NOW).reason == "3 of 14 days scored"
    assert select(TEMPERATURE, ranked, 14, {}, None, NOW).reason == NOTHING_FRESH
    unranked = [Score(*nws, 1.0, False)]
    assert select(TEMPERATURE, unranked, 14, good, None, NOW).reason == NOTHING_RANKED
    chosen = select(TEMPERATURE, ranked, 14, good, None, NOW)
    assert (chosen.key, chosen.bias_c, chosen.reason) == (ecmwf, 0.6, BEST)
    # A tie on value goes to the name, so the order does not depend on input order, and
    # "nws" sorts first, so a tie keeps the fixed source.
    tied = [Score(*ecmwf, 1.0, True), Score(*nws, 1.0, True)]
    assert select(TEMPERATURE, tied, 14, good, None, NOW).key == nws
    # The margin is strict: exactly 0.2 °C better replaces the incumbent.
    edge = [Score(*nws, 1.0, True), Score(*ecmwf, 0.8, True)]
    assert select(TEMPERATURE, edge, 14, good, nws, NOW).key == ecmwf
    inside = [Score(*nws, 1.0, True), Score(*ecmwf, 0.81, True)]
    assert select(TEMPERATURE, inside, 14, good, nws, NOW).key == nws


def test_scores_from_a_verification_document() -> None:
    doc = {
        "temperature": [
            {
                "source": "nws",
                "model": "gridpoint",
                "lead_h": 24,
                "mae_c": 1.0,
                "bias_c": -0.4,
                "rank": 1,
            },
            {
                "source": "nws",
                "model": "gridpoint",
                "lead_h": 48,
                "mae_c": 2.0,
                "bias_c": 0.0,
                "rank": 1,
            },
            {
                "source": "open-meteo",
                "model": "gfs_hrrr",
                "lead_h": 24,
                "mae_c": 1.5,
                "bias_c": 0.9,
                "rank": None,
            },
        ],
        "rain": [{"source": "nws", "model": "gridpoint", "lead_h": 24, "brier": 0.08, "rank": 1}],
    }
    got = scores_from(doc)
    assert got[TEMPERATURE] == [
        Score("nws", "gridpoint", 1.0, True, -0.4),
        Score("open-meteo", "gfs_hrrr", 1.5, False, 0.9),
    ]
    assert got[RAIN_CHANCE] == [Score("nws", "gridpoint", 0.08, True)]
    assert scores_from({}) == {TEMPERATURE: [], RAIN_CHANCE: []}
