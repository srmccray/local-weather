"""US-0107 properties of the retry policy (ADR-0033 §1, ADR-0009)."""

from __future__ import annotations

from datetime import UTC, datetime
from email.utils import format_datetime
from typing import Any

import httpx
from hypothesis import given
from hypothesis import strategies as st

from providers.retry import classify, retryable
from providers.retry_policy import (
    BASE_WAITS,
    JITTER,
    RETRY_AFTER_CAP_S,
    RETRY_STATUSES,
    RunBudget,
    backoff,
    classify_status,
    retry_after,
)

CLASSES = {"transient", "rate_limited", "client", "parse", "unknown"}
REQUEST = httpx.Request("GET", "http://localhost/x")


@given(st.integers(min_value=1, max_value=2), st.floats(min_value=0, max_value=1))
def test_backoff_stays_within_its_jittered_bounds(attempt: int, rand: float) -> None:
    base = BASE_WAITS[attempt - 1]
    assert base * (1 - JITTER) - 1e-9 <= backoff(attempt, rand) <= base * (1 + JITTER) + 1e-9


def test_backoff_is_about_two_then_eight_seconds() -> None:
    assert backoff(1, 0.5) == 2.0
    assert backoff(2, 0.5) == 8.0
    assert backoff(1, 0.0) == 1.5
    assert backoff(2, 1.0) == 10.0


@given(st.one_of(st.none(), st.text(max_size=40), st.floats(allow_nan=True).map(str)))
def test_retry_after_is_capped_or_none(header: str | None) -> None:
    wait = retry_after(header, 1_000_000.0)
    assert wait is None or 0 <= wait <= RETRY_AFTER_CAP_S


def test_retry_after_reads_seconds_and_dates() -> None:
    assert retry_after("3", 0) == 3.0
    assert retry_after("21", 0) is None
    assert retry_after("-5", 0) == 0.0
    assert retry_after("soon", 0) is None
    now = datetime(2026, 12, 28, 16, 0, tzinfo=UTC)
    later = format_datetime(datetime(2026, 12, 28, 16, 0, 10, tzinfo=UTC), usegmt=True)
    assert retry_after(later, now.timestamp()) == 10.0


@given(st.integers(min_value=-1000, max_value=1000))
def test_classify_is_total_over_statuses(status: int) -> None:
    assert classify_status(status) in CLASSES
    assert classify(status) == classify_status(status)


def test_classify_names_each_kind() -> None:
    assert classify(429) == "rate_limited"
    assert classify(502) == "transient"
    assert classify(501) == "transient"
    assert classify(404) == "client"
    assert classify(302) == "unknown"
    assert classify(httpx.ReadTimeout("t", request=REQUEST)) == "transient"
    assert classify(httpx.ConnectError("c", request=REQUEST)) == "transient"
    assert classify(TimeoutError()) == "transient"
    assert classify(ValueError("bad json")) == "parse"
    assert classify(KeyError("properties")) == "parse"
    assert classify(RuntimeError("?")) == "unknown"
    response = httpx.Response(503, request=REQUEST)
    error = httpx.HTTPStatusError("x", request=REQUEST, response=response)
    assert classify(error) == "transient"


@given(st.integers(min_value=100, max_value=599))
def test_only_the_gateway_family_and_429_are_retried(status: int) -> None:
    assert retryable(status) == (status in RETRY_STATUSES)


def test_transport_errors_are_retried_and_parse_errors_are_not() -> None:
    assert retryable(httpx.ReadTimeout("t", request=REQUEST))
    assert retryable(httpx.RemoteProtocolError("p", request=REQUEST))
    assert not retryable(ValueError("x"))


@given(st.floats(min_value=0, max_value=100), st.floats(min_value=0, max_value=100))
def test_the_budget_allows_a_wait_only_if_it_ends_by_the_deadline(now: float, wait: float) -> None:
    budget = RunBudget(deadline=50.0, clock=lambda: now)
    assert budget.allows(wait) == (now + wait <= 50.0)


def test_the_budget_reports_attempts_since_a_mark() -> None:
    budget = RunBudget(deadline=60.0)
    assert budget.since(budget.mark()) == (1, None)
    budget.requests.append((1, 200))
    mark = budget.mark()
    budget.requests.extend([(3, 502), (1, None)])
    assert budget.since(mark) == (3, 502)


def test_classify_boundaries() -> None:
    assert [classify_status(s) for s in (399, 400, 499, 500, 599, 600)] == [
        "unknown",
        "client",
        "client",
        "transient",
        "transient",
        "unknown",
    ]


def test_backoff_clamps_its_randomness() -> None:
    assert backoff(2, 1.5) == 10.0
    assert backoff(1, -1.0) == 1.5
    assert backoff(3, 0.5) == 8.0


def test_retry_after_allows_exactly_the_cap() -> None:
    assert retry_after(str(RETRY_AFTER_CAP_S), 0) == RETRY_AFTER_CAP_S
    assert retry_after("nan", 0) is None


def test_a_wait_ending_exactly_at_the_deadline_is_allowed() -> None:
    assert RunBudget(deadline=50.0, clock=lambda: 10.0).allows(40.0)
    assert not RunBudget(deadline=50.0, clock=lambda: 10.0).allows(40.5)


def test_a_fresh_budget_is_a_minute_and_skips_waits_against_fixtures() -> None:
    import asyncio
    import time

    budget = RunBudget.starting_now(fixtures=True)
    assert 59 <= budget.deadline - time.monotonic() <= 60
    assert RunBudget.starting_now(fixtures=False, seconds=5).deadline - time.monotonic() <= 5
    start = time.monotonic()
    asyncio.run(budget.sleep(30))
    assert time.monotonic() - start < 1


class Scripted(httpx.AsyncBaseTransport):
    """Answers each request with the next scripted status or exception."""

    def __init__(self, script: list[int | BaseException]) -> None:
        self.script = script
        self.hits = 0

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        self.hits += 1
        step = self.script.pop(0) if self.script else 200
        if isinstance(step, BaseException):
            raise step
        return httpx.Response(step, request=request)


def send(
    script: list[int | BaseException], deadline: float = 60.0
) -> tuple[Any, Scripted, RunBudget]:
    import asyncio

    from providers.retry import RetryTransport

    now = [0.0]

    async def sleep(seconds: float) -> None:
        now[0] += seconds

    inner = Scripted(script)
    budget = RunBudget(deadline=deadline, sleep=sleep, clock=lambda: now[0], rand=lambda: 0.5)

    async def go() -> Any:
        try:
            return (await RetryTransport(inner, budget).handle_async_request(REQUEST)).status_code
        except BaseException as error:  # the test inspects what escaped
            return error

    return asyncio.run(go()), inner, budget


def test_two_retries_then_success() -> None:
    result, inner, budget = send([502, 503, 200])
    assert (result, inner.hits, budget.requests) == (200, 3, [(3, 200)])


def test_three_failures_give_up_with_the_last_answer() -> None:
    result, inner, budget = send([502, 502, 502, 200])
    assert (result, inner.hits, budget.requests) == (502, 3, [(3, 502)])


def test_a_timeout_is_retried_and_a_parse_error_is_not() -> None:
    result, inner, _ = send([httpx.ReadTimeout("t", request=REQUEST), 200])
    assert (result, inner.hits) == (200, 2)
    result, inner, budget = send([ValueError("bad")])
    assert isinstance(result, ValueError) and inner.hits == 1
    assert budget.requests == [(1, None)]


def test_three_timeouts_raise_the_last() -> None:
    timeouts: list[int | BaseException] = [httpx.ReadTimeout("t", request=REQUEST)] * 3
    result, inner, budget = send(timeouts)
    assert isinstance(result, httpx.ReadTimeout) and inner.hits == 3
    assert budget.requests == [(3, None)]


def test_no_retry_past_the_deadline() -> None:
    result, inner, _ = send([502, 200], deadline=1.0)
    assert (result, inner.hits) == (502, 1)
    result, inner, _ = send([httpx.ConnectError("c", request=REQUEST), 200], deadline=1.0)
    assert isinstance(result, httpx.ConnectError) and inner.hits == 1


def test_a_long_retry_after_fails_at_once() -> None:
    import asyncio

    from providers.retry import RetryTransport

    class Long(httpx.AsyncBaseTransport):
        hits = 0

        async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
            Long.hits += 1
            return httpx.Response(429, headers={"Retry-After": "120"}, request=request)

    budget = RunBudget(deadline=60.0)
    response = asyncio.run(RetryTransport(Long(), budget).handle_async_request(REQUEST))
    assert (response.status_code, Long.hits) == (429, 1)
