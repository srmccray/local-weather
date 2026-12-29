"""ADR-0009 properties for ingestion.failure_alarms (TASK-0110)."""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from ingestion.failure_alarms import THRESHOLD, LedgerRow, alarm_for, consecutive_failures

FAILED = LedgerRow("failed", "transient", 503)
OK = LedgerRow("succeeded")
rows = st.lists(st.sampled_from([FAILED, OK, LedgerRow("failed", "client", 404)]), max_size=8)


@given(rows)
def test_the_count_is_the_failures_before_the_newest_success(history: list[LedgerRow]) -> None:
    count = consecutive_failures(history)
    assert all(r.status == "failed" for r in history[:count])
    assert count == len(history) or history[count].status != "failed"


@given(rows)
def test_a_success_on_top_counts_zero(history: list[LedgerRow]) -> None:
    assert consecutive_failures([OK, *history]) == 0


@given(rows)
def test_alarms_fire_only_at_the_threshold_and_on_the_first_recovery(
    history: list[LedgerRow],
) -> None:
    message = alarm_for("nws-marine", history)
    if not history:
        assert message is None
    elif history[0].status == "failed":
        assert (message is not None) is (consecutive_failures(history) == THRESHOLD)
    else:
        assert (message == "nws-marine recovered") is (
            consecutive_failures(history[1:]) >= THRESHOLD
        )
        assert message in (None, "nws-marine recovered")


def test_the_alarm_names_the_provider_class_and_status() -> None:
    assert alarm_for("nws-marine", [FAILED] * 3) == (
        "nws-marine failed 3 runs in a row (transient, 503)"
    )
    no_status = LedgerRow("failed", "parse")
    assert alarm_for("open-meteo", [no_status] * 3) == "open-meteo failed 3 runs in a row (parse)"
    assert alarm_for("x", [LedgerRow("failed")] * 3) == "x failed 3 runs in a row (unknown)"
    assert alarm_for("x", [FAILED] * 2) is None
    assert alarm_for("x", [FAILED] * 4) is None
    assert alarm_for("x", [OK, *[FAILED] * 3]) == "x recovered"
    assert alarm_for("x", [OK, *[FAILED] * 2]) is None
    assert alarm_for("x", [OK, OK, *[FAILED] * 3]) is None
