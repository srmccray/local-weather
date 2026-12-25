"""ADR-0009 properties for forecasts.alerts (TASK-0013)."""

from __future__ import annotations

import random
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from forecasts.alerts import (
    AlertRecord,
    active,
    digest,
    ends_at,
    ordered,
    severity_rank,
    significance_rank,
)

NOW = datetime(2026, 12, 25, 12, tzinfo=UTC)
FETCH = NOW - timedelta(minutes=5)
EVENTS = (
    "Coastal Flood Warning",
    "Coastal Flood Watch",
    "Wind Advisory",
    "Special Weather Statement",
    "Red Flag Warning",
    "Winter Storm Watch",
)
SEVERITIES = ("Extreme", "Severe", "Moderate", "Minor", "Unknown")
moments = st.one_of(st.none(), st.integers(-72, 72).map(lambda h: NOW + timedelta(hours=h)))


def alert(id_: str, **overrides: object) -> AlertRecord:
    base = AlertRecord(
        id=id_,
        event="Wind Advisory",
        status="Actual",
        message_type="Alert",
        severity="Minor",
        urgency="Expected",
        certainty="Likely",
        headline=None,
        description=None,
        instruction=None,
        area="Island",
        zones=("WAZ333",),
        references=(),
        sent=NOW - timedelta(hours=1),
        effective=None,
        onset=None,
        expires=NOW + timedelta(hours=6),
        ends=None,
        last_seen_at=FETCH,
    )
    return replace(base, **overrides)  # type: ignore[arg-type]


@st.composite
def alert_sets(draw: st.DrawFn) -> list[AlertRecord]:
    n = draw(st.integers(min_value=0, max_value=8))
    out = []
    for i in range(n):
        out.append(
            alert(
                f"a{i}",
                event=draw(st.sampled_from(EVENTS)),
                severity=draw(st.sampled_from(SEVERITIES)),
                onset=draw(moments),
                sent=draw(moments),
            )
        )
    return out


@given(alert_sets(), st.randoms(use_true_random=False))
def test_ordering_is_total_and_permutation_free(
    alerts: list[AlertRecord], rnd: random.Random
) -> None:
    shuffled = alerts[:]
    rnd.shuffle(shuffled)
    assert ordered(shuffled) == ordered(alerts)
    result = ordered(alerts)
    ranks = [significance_rank(a.event) for a in result]
    assert ranks == sorted(ranks)
    seen_non_warning = False
    for a in result:
        if not a.event.endswith("Warning"):
            seen_non_warning = True
        else:
            assert not seen_non_warning, "a Warning came after a lesser alert"


@given(alert_sets(), st.randoms(use_true_random=False))
def test_digest_depends_only_on_the_set(alerts: list[AlertRecord], rnd: random.Random) -> None:
    shuffled = alerts[:]
    rnd.shuffle(shuffled)
    assert digest(shuffled) == digest(alerts)
    extra = alert("extra-id")
    assert digest([*alerts, extra]) != digest(alerts)
    if alerts:
        assert digest(alerts[1:]) != digest(alerts)
        updated = replace(alerts[0], message_type="Update")
        assert digest([updated, *alerts[1:]]) != digest(alerts)


@given(alert_sets(), st.data())
def test_referenced_alerts_are_never_active(alerts: list[AlertRecord], data: st.DataObject) -> None:
    if not alerts:
        return
    target = data.draw(st.sampled_from(alerts))
    update = alert("update-id", references=(target.id,))
    result = active([*alerts, update], FETCH, NOW)
    assert target.id not in {a.id for a in result}
    assert "update-id" in {a.id for a in result}


def test_active_rules() -> None:
    live = alert("live")
    stale = alert("stale", last_seen_at=FETCH - timedelta(hours=1))
    cancel = alert("cancel", message_type="Cancel")
    test_msg = alert("test", status="Test")
    ended = alert("ended", ends=NOW - timedelta(minutes=1))
    expired = alert("expired", expires=NOW)
    open_ended = alert("open", expires=None)
    ends_later = alert("later", ends=NOW + timedelta(minutes=1), expires=NOW - timedelta(hours=1))
    everything = [live, stale, cancel, test_msg, ended, expired, open_ended, ends_later]
    assert {a.id for a in active(everything, FETCH, NOW)} == {"live", "open", "later"}
    assert active(everything, None, NOW) == []
    assert ends_at(ends_later) == ends_later.ends and ends_at(live) == live.expires


def test_ranks_and_tiebreaks() -> None:
    assert [significance_rank(e) for e in EVENTS] == [0, 1, 2, 3, 0, 1]
    assert [severity_rank(s) for s in SEVERITIES] == [0, 1, 2, 3, 4]
    assert severity_rank("Bogus") == 4
    early, late, unset = (
        alert("b", onset=NOW),
        alert("a", onset=NOW + timedelta(hours=1)),
        alert("c", onset=None),
    )
    assert [a.id for a in ordered([unset, late, early])] == ["b", "a", "c"]
    newer = alert("y", sent=NOW)
    older = alert("x", sent=NOW - timedelta(hours=2))
    assert [a.id for a in ordered([older, newer])] == ["y", "x"]
    assert [a.id for a in ordered([alert("z"), alert("m")])] == ["m", "z"]
    severe = alert("s", severity="Severe")
    assert ordered([alert("minor"), severe])[0] is severe


@pytest.mark.parametrize("sent", [None, NOW])
def test_digest_handles_missing_sent(sent: datetime | None) -> None:
    assert len(digest([alert("a", sent=sent)])) == 64
    assert digest([]) == digest([])
