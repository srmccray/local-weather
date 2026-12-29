---
id: SPIKE-0106
title: 'SPIKE: Retry policy, budgets and the error taxonomy'
status: Graduated
prs: ["#95"]
dependencies: []
governing_adrs:
- ADR-0018
- ADR-0020
- ADR-0021
governing_prds:
- PRD-0017
governing_stories: []
target_bc: ingestion
target_release: M16
hypothesis: One shared retrying transport, a five-minute catch-up and a classified ledger turn a provider's bad minute into no lost data, inside the 90 s Lambda, with no new dependency and no URL or coordinates in any stored error.
timebox: 1d
persona: Dev
slice_type: spike
---

# SPIKE-0106: Retry policy, budgets and the error taxonomy

## Hypothesis
One shared retrying transport, a catch-up a few minutes after the hour, and a classified ledger turn a provider's bad minute into no lost data. It fits inside the 90 s Lambda, adds no dependency, and stores no URL or coordinates in any error.

## Method (timebox 1 day, 2026-12-28)
1. **The incident.** At 16:00 UTC on 2026-12-28, NWS returned a 502 to all four NWS feeds in the collector's run. The prod ledger was read for counts and error classes only.
2. **The code paths.**
   - `ingestion/collector.py`: sources run in sequence; `due()` keys off the last success, with 10 minutes of jitter.
   - The `build_*_adapter` factories: one `httpx.AsyncClient` each, with 10–15 s timeouts.
   - The `*_collection.py` modules: `record_failed_run(provider, f"{type}: {error}")`.
   - The 15-minute alert poller.
   - The infra schedules and alarms in `infra/lib/weather-stack.ts`.
3. **Budgets.** The Lambda timeout (90 s), the sequential source loop, and the per-request timeouts.
4. **Privacy.** What an `httpx` error message contains, and whether any provider URL carries the precise home coordinates (ADR-0021).

## Findings
- **Nothing retries.** Each adapter makes one attempt. A 502 fails the source until the next hourly run, because `due()` waits for the cadence since the last success.
- **The cost of 16:00.**
  - Observations lost nothing: the next run's 3-hour window re-fetched them.
  - The NWS forecast and marine text each lost one vintage.
  - The correction to PRD-0017: **alerts did not lose an hour.** The 15-minute alert poller (TASK-0033) kept checking. Only the hourly ledger row for `nws-alerts` failed.
- **Errors are free text.** The message of `httpx.HTTPStatusError` includes the request URL.
  - **No privacy leak today.** Every provider sends town-level coordinates (`TOWN_LAT` and `TOWN_LON` to two decimals), and the AirNow key is redacted.
  - **But it can't be classified.** The coverage grid cannot tell a transient 502 from a schema change.
  - **And it's fragile.** A future adapter could put something private in a URL.
- **The budget.**
  - The Lambda allows 90 s, and the sources run one after another.
  - **Worst case.** Two retries at 2 s and 8 s, with 10–15 s timeouts, could cost one dead provider 40–55 s. Four dead NWS feeds would blow the budget.
  - **So the run needs a shared budget.** No retry may start a wait that ends past a deadline: 60 s after the run starts, which leaves 30 s for the database write and publishing.
- **The catch-up is almost free.**
  - Because `due()` keys off the last success, a second schedule a few minutes after the hour re-runs exactly the sources that failed.
  - A source that succeeded at :00 has 5 minutes on it, and is skipped.
  - Restricting the catch-up to sources whose newest ledger row failed keeps it from touching anything else.
  - **Why :05 and not :10.** At :05 the next hourly run is 55 minutes away, which is past the 50-minute jitter floor, so the hourly cadence is kept. A catch-up at :10 or later could make the next :00 skip the source.
- **The alarms.**
  - **What exists.** `CollectorNotRunningAlarm` fires on no successful run for 3 hours, across all sources.
  - **What it misses.** One provider failing for hours while the others succeed raises nothing.
  - **The options.** A CloudWatch alarm per provider would cost about $1 a month for ten, and still could not say which error. The collector can publish one message to the existing monitoring topic itself, when a provider's third consecutive failure is recorded, and one more when it recovers. That is free, and names the provider, the error class and the status.
- **Read models never go backwards already.** Read models are published from the database only when rows were written, so a failed fetch leaves the last good model and its `generated_at` in place. It needs a test, not code.
- **No new dependency.** A wrapping `httpx.AsyncBaseTransport` is about 80 lines, and works with the fakes the tests already inject (ADR-0020).

## Decision
Graduated into [ADR-0033](../../adrs/accepted/adr-0033-collection-retries-catch-up-and-failure-alarms.md), and TASK-0107 to TASK-0110 (Group W):

| Slice | What | Task |
|---|---|---|
| W1 | `RetryTransport` in every adapter, with the run budget; read models never go backwards | TASK-0107 |
| W2 | `error_class`, `http_status` and `attempts` in the ledger; "recovered" in the coverage grid | TASK-0108 |
| W3 | The catch-up at :05 for sources whose newest run failed | TASK-0109 |
| W4 | One message to the monitoring topic at the third consecutive failure, and one on recovery | TASK-0110 |

## Sources
- RFC 9110 [§10.2.3 Retry-After](https://www.rfc-editor.org/rfc/rfc9110#section-10.2.3) and [§15.6 Server Error 5xx](https://www.rfc-editor.org/rfc/rfc9110#section-15.6).
- AWS Architecture Blog, [Exponential Backoff And Jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/).
- HTTPX, [Transports](https://www.python-httpx.org/advanced/transports/).
