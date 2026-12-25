"""ADR-0009 properties for forecasts.alert_diff (TASK-0033)."""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from forecasts.alert_diff import AlertDiff, changed, diff

ids = st.lists(st.text(alphabet="abcdef0123", min_size=1, max_size=4), max_size=12)


@given(ids, ids)
def test_diff_is_symmetric(a: list[str], b: list[str]) -> None:
    forward, backward = diff(a, b), diff(b, a)
    assert forward.added == backward.removed and forward.removed == backward.added
    assert set(forward.added) == set(b) - set(a) and set(forward.removed) == set(a) - set(b)
    assert list(forward.added) == sorted(forward.added)
    assert list(forward.removed) == sorted(forward.removed)


@given(ids)
def test_diff_with_itself_is_empty(a: list[str]) -> None:
    assert diff(a, a) == AlertDiff((), ()) and diff(a, list(reversed(a))).empty


def test_changed_and_empty() -> None:
    assert changed(None, "x") and changed("x", "y") and not changed("x", "x")
    assert not AlertDiff(("a",), ()).empty and not AlertDiff((), ("a",)).empty
