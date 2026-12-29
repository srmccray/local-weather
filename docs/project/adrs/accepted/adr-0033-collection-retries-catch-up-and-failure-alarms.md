# ADR-0033: Collection Retries, Catch-Up and Failure Alarms

## Status
Accepted

## Date
2026-12-28

## Context
On 2026-12-28 at 16:00 UTC one NWS 502 failed all four NWS feeds for an hour. Nothing retries, errors are stored as free text, and no alarm notices one provider failing while the others succeed ([SPIKE-0106](../../backlog/complete/0106-spike-retry-policy-budgets-and-the-error-taxonomy.md)). The collector runs its sources one after another in a 90 s Lambda (ADR-0018).

## Decision
1. **One retrying transport.** `providers/retry.py` defines `RetryTransport`, an `httpx.AsyncBaseTransport` that wraps each adapter's transport, live or fake.
   - **Retried:** timeouts, connection and protocol errors, 429, 500, 502, 503 and 504.
   - **How:** two retries, after about 2 s and 8 s with ±25 % jitter.
   - **`Retry-After`** (seconds or an HTTP date) is honoured when it is 20 s or less. A longer one fails the request as rate-limited.
   - **Not retried:** any other 4xx, and a parse failure.
   - It counts attempts and keeps the last status.
2. **One run budget.** The collector gives every transport in a run one deadline, 60 s after the run starts. A retry whose wait would end past it is not made.
3. **A classified ledger.** `ingestion_runs` gains three columns:
   - `error_class`: `transient`, `rate_limited`, `client`, `parse` or `unknown`
   - `http_status`, nullable
   - `attempts`, default 1

   The `error` text becomes the exception's type name and the status, never its message, so no URL or query reaches the database or the logs. A succeeded run with more than one attempt shows as **recovered** in the coverage grid.
4. **The catch-up.** A second schedule, `cron(5 * * * ? *)`, invokes `{"job": "collect", "catch_up": true}`. It runs only the sources that are due and whose newest ledger row failed. At :05 the next hourly run is 55 minutes away, past the 50-minute jitter floor, so the hourly cadence is kept.
5. **Failure alarms.**
   - **When.** When a provider's third consecutive failed run is recorded, the collector publishes one message to the existing monitoring topic, through an `AlarmSink` port with a fake in tests.
   - **What it says.** The provider, the error class and the status.
   - **Recovery.** One more message when that provider next succeeds.
   - **Never more.** A fourth or later failure publishes nothing.
6. **Read models never go backwards.** Publishing stays tied to rows written, so a failed fetch keeps the last good read model and its `generated_at`.

## Consequences
- A provider's bad minute costs nothing in the common case, and at most five minutes otherwise.
- A real outage pages once, by provider, and says when it is over.
- The ledger and logs hold no request URLs, whatever a future adapter sends.
- The catch-up is one more Lambda invocation an hour, usually doing nothing but one ledger query.
