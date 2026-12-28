"""TASK-0087 properties: start before end, dry has no start, more rain never dries out."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from hypothesis import given
from hypothesis import strategies as st

from forecasts.nowcast import (
    MODELS,
    SLOT,
    Slot,
    confidence,
    deferring_alert,
    intensity,
    nowcast,
    nowcast_doc,
    runs,
    slots,
)
from providers.open_meteo import NOWCAST_MODELS, NOWCAST_REQUEST, NOWCAST_SLOTS

T0 = datetime(2026, 12, 28, 15, tzinfo=UTC)
A, B = MODELS
amounts = st.sampled_from([0.0, 0.0, 0.05, 0.1, 0.3, 0.8, 2.5])


def cast(a: list[float], b: list[float] | None = None, snow: float = 0.0) -> tuple[Slot, ...]:
    out = []
    for i, x in enumerate(a):
        rain = {A: x} if b is None else {A: x, B: b[i]}
        out.append(Slot(T0 + i * SLOT, rain, {m: snow for m in rain}))
    return tuple(out)


pairs = st.integers(1, 8).flatmap(
    lambda n: st.tuples(
        st.lists(amounts, min_size=n, max_size=n), st.lists(amounts, min_size=n, max_size=n)
    )
)


@given(pairs)
def test_start_end_and_dry(pair: tuple[list[float], list[float]]) -> None:
    n = nowcast(cast(*pair))
    assert n is not None
    if n.kind == "rain":
        assert n.start is not None and (n.end is None or n.start < n.end)
        assert n.confidence == "high" and n.intensity in ("light", "moderate", "heavy")
    else:
        assert n.start is None and n.end is None and n.intensity is None
    if all(x < 0.1 for x in (*pair[0], *pair[1])):
        assert n.kind == "dry"


@given(pairs, st.floats(0.1, 5))
def test_more_rain_never_dries(pair: tuple[list[float], list[float]], extra: float) -> None:
    before = nowcast(cast(*pair))
    after = nowcast(cast([x + extra for x in pair[0]], [x + extra for x in pair[1]]))
    assert before is not None and after is not None
    assert after.kind != "dry"


@given(st.lists(amounts, min_size=1, max_size=8))
def test_one_model_is_never_high_confidence(a: list[float]) -> None:
    n = nowcast(cast(a))
    assert n is not None and n.confidence == "low" and n.kind in ("dry", "showers")
    assert n.models == (A,)


@given(st.lists(st.booleans(), max_size=12))
def test_runs_cover_exactly_the_true_flags(flags: list[bool]) -> None:
    found = runs(flags)
    covered = {i for a, b in found for i in range(a, b + 1)}
    assert covered == {i for i, f in enumerate(flags) if f}
    assert all(b2[0] > b1[1] + 1 for b1, b2 in zip(found, found[1:], strict=False))


def test_models_match_the_provider_request() -> None:
    assert NOWCAST_MODELS == MODELS and NOWCAST_SLOTS == 8 and NOWCAST_REQUEST == 9


def test_intensity_and_wet_bounds() -> None:
    assert [intensity(r) for r in (0.4, 2.49, 2.5, 7.59, 7.6)] == [
        "light", "light", "moderate", "moderate", "heavy"
    ]  # fmt: skip
    assert Slot(T0, {A: 0.1}).wet() and not Slot(T0, {A: 0.09}).wet()
    assert not Slot(T0).wet() and Slot(T0).consensus() is None
    assert Slot(T0, {A: 0.0, B: 0.3}).consensus() == 0.15
    assert Slot(T0, {A: 0.0, B: 0.3}).wet(B) and not Slot(T0, {A: 0.0, B: 0.3}).wet(A)
    assert Slot(T0).end == T0 + SLOT


def test_confidence_rules() -> None:
    wet = [0.0, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0]
    assert confidence(cast(wet, wet), MODELS) == "high"
    assert confidence(cast(wet), (A,)) == "low"
    # A start one slot apart disagrees in two slots, unless the rain runs to the horizon.
    late = [0.0, 0.0, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0]
    assert confidence(cast(wet, late), MODELS) == "low"
    to_end, to_end_late = [0.0] + [0.3] * 7, [0.0, 0.0] + [0.3] * 6
    assert confidence(cast(to_end, to_end_late), MODELS) == "high"
    far = [0.0, 0.0, 0.0] + [0.3] * 5
    assert confidence(cast(to_end_late, far), MODELS) == "high"
    assert confidence(cast(to_end, far), MODELS) == "low"  # two slots apart
    assert confidence(cast(wet, [0.0] * 8), MODELS) == "low"
    assert confidence(cast([0.0] * 8, [0.0] * 8), MODELS) == "high"
    # Two disagreeing slots of 8 is still 6 < 7.
    split = [0.3, 0.0, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0]
    assert confidence(cast(split, [0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]), MODELS) == "low"
    # Short casts need every slot to agree up to 7.
    assert confidence(cast([0.3, 0.0], [0.3, 0.3]), MODELS) == "low"
    assert confidence(cast([0.3, 0.3], [0.3, 0.3]), MODELS) == "high"


def test_rain_shapes() -> None:
    now = nowcast(cast([0.3, 0.3] + [0.0] * 6, [0.3, 0.3] + [0.0] * 6))
    assert now is not None and now.start == T0 and now.end == T0 + 2 * SLOT
    long = nowcast(cast([0.0] + [2.0] * 7, [0.0] + [2.0] * 7))
    assert long is not None and long.end is None and long.intensity == "heavy"
    assert long.start == T0 + SLOT
    moderate = nowcast(cast([0.0, 0.7, 0.0, 0.0], [0.0, 0.7, 0.0, 0.0]))
    assert moderate is not None and moderate.intensity == "moderate"
    snowy = nowcast(cast([0.0, 0.3, 0.0, 0.0], [0.0, 0.3, 0.0, 0.0], snow=0.11))
    assert snowy is not None and snowy.snow
    slushy = nowcast(cast([0.0, 0.3, 0.0, 0.0], [0.0, 0.3, 0.0, 0.0], snow=0.1))
    assert slushy is not None and not slushy.snow
    assert nowcast(()) is None and nowcast((Slot(T0),)) is None


def test_alerts_and_doc() -> None:
    assert deferring_alert([("Flood Watch", ["PZZ134"])]) is None
    assert deferring_alert([("Wind Advisory", ["WAZ333"])]) is None
    assert deferring_alert(
        [("Winter Weather Advisory", ["WAC029"]), ("Flood Watch", ["WAZ333"])]
    ) == ("Winter Weather Advisory")
    showers = nowcast(
        cast([0.3, 0.0, 0.3, 0.0], [0.3, 0.0, 0.3, 0.0]), [("Flood Watch", ["WAZ333"])]
    )
    assert showers is not None and showers.kind == "showers" and showers.alert is None
    doc = nowcast_doc(nowcast(cast([0.0, 0.3], [0.0, 0.5])) or showers)
    assert doc == {
        "kind": "rain",
        "start": (T0 + SLOT).isoformat(),
        "end": None,
        "intensity": "light",
        "precip": "rain",
        "confidence": "high",
        "models": list(MODELS),
        "alert": None,
        "horizon": (T0 + 2 * SLOT).isoformat(),
        "slots": [
            {"start": T0.isoformat(), "rate_mmh": 0.0},
            {"start": (T0 + SLOT).isoformat(), "rate_mmh": 1.6},
        ],
    }
    assert nowcast_doc(showers)["precip"] is None


def test_slots_from_a_payload() -> None:
    labels = [(T0 + (k + 1) * SLOT).strftime("%Y-%m-%dT%H:%M") for k in range(10)]
    payload = {
        "minutely_15": {
            "time": labels,
            f"precipitation_{A}": [0.1 * k for k in range(10)],
            f"snowfall_{A}": [0.0] * 9 + [None],
            f"precipitation_{B}": [None] * 10,
        }
    }
    got = slots(payload, T0 + SLOT)  # the slot ending at 15:15 has passed
    assert len(got) == 8 and got[0].start == T0 + SLOT
    assert got[0].rain == {A: 0.1} and got[0].snow_cm == {A: 0.0}
    assert all(B not in s.rain for s in got)
    tail = slots(payload, T0 + 9 * SLOT)
    assert [s.start for s in tail] == [T0 + 9 * SLOT] and tail[0].snow_cm == {A: 0.0}
    offset = {"minutely_15": {"time": ["2026-12-28T15:15+00:00"], f"precipitation_{A}": [True]}}
    assert slots(offset, T0)[0].rain == {}
    assert slots({}, T0) == () and slots({"minutely_15": None}, T0) == ()
    short = {"minutely_15": {"time": labels[:2], f"precipitation_{A}": [0.5]}}
    assert [s.rain for s in slots(short, T0)] == [{A: 0.5}, {}]


def test_nine_labels_from_the_current_quarter_leave_eight_ahead() -> None:
    # At 15:09 Open-Meteo's first label is 15:00, which covers 14:45-15:00: already past.
    now = T0 + timedelta(minutes=9)
    labels = [(T0 + k * SLOT).strftime("%Y-%m-%dT%H:%M") for k in range(NOWCAST_REQUEST)]
    payload = {"minutely_15": {"time": labels, f"precipitation_{A}": [0.0] * NOWCAST_REQUEST}}
    got = slots(payload, now)
    assert len(got) == NOWCAST_SLOTS
    assert got[0].start == T0 and got[-1].start + SLOT == T0 + NOWCAST_SLOTS * SLOT
