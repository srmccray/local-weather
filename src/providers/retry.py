"""Retries for transient provider errors (TASK-0107, ADR-0033 §1, §2).

``RetryTransport`` wraps an adapter's transport, live or fake, and applies the pure policy
in ``providers/retry_policy.py``: timeouts, connection and protocol errors, 429 and the 5xx
gateway family are retried twice; other 4xx answers and parse failures never are.
"""

from __future__ import annotations

import time

import httpx

from providers.retry_policy import (
    BASE_WAITS,
    RETRY_STATUSES,
    ErrorClass,
    RunBudget,
    backoff,
    classify_status,
    current_budget,
    retry_after,
)

__all__ = [
    "RetryTransport",
    "RunBudget",
    "classify",
    "current_budget",
    "describe",
    "retryable",
    "retrying",
    "status_of",
]


def classify(failure: BaseException | int) -> ErrorClass:
    """The ledger class of a failed request: an exception, or an HTTP status."""
    if isinstance(failure, int):
        return classify_status(failure)
    if isinstance(failure, httpx.HTTPStatusError):
        return classify_status(failure.response.status_code)
    if isinstance(failure, httpx.TimeoutException | httpx.NetworkError | httpx.RemoteProtocolError):
        return "transient"
    if isinstance(failure, TimeoutError):
        return "transient"
    if isinstance(failure, ValueError | KeyError | TypeError):
        return "parse"
    return "unknown"


def status_of(failure: BaseException) -> int | None:
    """The HTTP status behind a failed request, if it got an answer."""
    if isinstance(failure, httpx.HTTPStatusError):
        return failure.response.status_code
    return None


def describe(failure: BaseException) -> str:
    """A failure for the ledger and logs: the exception's type and any status, never its
    message, so no URL, query or key is ever stored (ADR-0033 §3, ADR-0021)."""
    status = status_of(failure)
    name = type(failure).__name__
    return f"{name} {status}" if status is not None else name


def retryable(failure: BaseException | int) -> bool:
    if isinstance(failure, int):
        return failure in RETRY_STATUSES
    return isinstance(
        failure, httpx.TimeoutException | httpx.NetworkError | httpx.RemoteProtocolError
    )


class RetryTransport(httpx.AsyncBaseTransport):
    def __init__(self, inner: httpx.AsyncBaseTransport, budget: RunBudget) -> None:
        self.inner = inner
        self.budget = budget

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        attempt = 0
        status: int | None = None
        try:
            while True:
                attempt += 1
                try:
                    response = await self.inner.handle_async_request(request)
                except BaseException as error:
                    if not retryable(error) or attempt > len(BASE_WAITS):
                        raise
                    wait = backoff(attempt, self.budget.rand())
                    if not self.budget.allows(wait):
                        raise
                    await self.budget.sleep(wait)
                    continue
                status = response.status_code
                if status not in RETRY_STATUSES or attempt > len(BASE_WAITS):
                    return response
                after = response.headers.get("Retry-After")
                if after is not None:
                    asked = retry_after(after, time.time())
                    if asked is None:
                        return response  # too long to wait: fail now, as rate-limited
                    wait = asked
                else:
                    wait = backoff(attempt, self.budget.rand())
                if not self.budget.allows(wait):
                    return response  # out of budget: the caller fails on this answer
                await response.aclose()
                await self.budget.sleep(wait)
        finally:
            self.budget.requests.append((attempt, status))

    async def aclose(self) -> None:
        await self.inner.aclose()


def retrying(inner: httpx.AsyncBaseTransport | None, *, fixtures: bool) -> RetryTransport:
    """Wrap an adapter's transport (``None`` meaning live HTTPS) in the run's retries."""
    budget = current_budget.get() or RunBudget.starting_now(fixtures=fixtures)
    return RetryTransport(inner or httpx.AsyncHTTPTransport(), budget)
