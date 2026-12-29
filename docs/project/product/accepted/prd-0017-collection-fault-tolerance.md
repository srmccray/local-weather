---
id: '0017'
title: Collection Fault Tolerance
status: Accepted
created: 2026-12-28
target_persona: Dev
component: ingestion
---

# PRD-0017 — Collection Fault Tolerance

## Who this is for

- **Dev**: wants a provider's bad minute to cost nothing, and a real outage to be visible and alarmed.
- **Wren**: wants the forecast, marine forecast and alerts to stay fresh when NWS blips.

## What the person cannot do today

- **No retries.** Each provider gets one attempt per run, with a 10–15 s timeout. Any error marks the run failed until the next scheduled run.
- **Evidence (prod, 2026-12-28 16:00 UTC).** All four NWS feeds (alerts, forecast, marine, observations) failed on one HTTP 502 and recovered at the next run. Every other provider ran. The 3-day ledger shows 4 failures in about 610 runs, all from that one minute.
  - Observations self-healed: NWS returns recent history, so the 16:00 hour still has 14 rows.
  - The forecast and marine forecast lost a vintage, and the hourly alert check was skipped, so those read models were an hour staler than they needed to be.
- **Errors are free text.** `ingestion_runs.error` holds the exception message, so the coverage grid cannot tell a transient 502 from a schema change, and nothing alarms on repeated failures of one provider.

## What good looks like

1. **Transient errors are retried within the run.** Timeouts, connection errors, 429 and 5xx get two retries with jittered backoff (about 2 s, then 8 s), honouring `Retry-After`. Anything else (4xx, a parse failure) fails at once.
2. **A failed run gets a catch-up.** A provider that still failed is retried once about 10 minutes later, rather than waiting for its next hourly slot.
3. **Failures are classified.** The ledger records `error_class` (transient, rate-limited, client, parse, unknown) and the HTTP status, never a URL or a response body. The coverage grid shows "recovered" for a run that succeeded on retry.
4. **Repeated failure alarms.** Three consecutive failed runs for one provider raise the existing alarm topic, naming the provider and the class.
5. **Read models never go backwards.** A failed fetch keeps the last good read model and its `generated_at`, so the freshness chips say how stale it is.

## What this does not do

- Fail over to a different provider for the same data. That is PRD-0019's territory.
- Retry inside tests against live services (ADR-0020). Fakes inject the failures.

## Checkable Outcomes

1. A fake that returns 502 then 200 produces one succeeded run with `attempts = 2`, and no failed run.
2. A fake that returns 404 fails at once, with `error_class = client` and no retry.
3. A provider that fails three runs in a row publishes one alarm, and none for one or two failures.
4. No error column or log line holds a URL, a query string or coordinates (checked by the existing leak scan).

## Linked User Stories

- [`US-0107`: Ride out a provider's bad minute](../../user_stories/accepted/us-0107-ride-out-a-provider-s-bad-minute.md)
- [`US-0108`: See why a run failed](../../user_stories/accepted/us-0108-see-why-a-run-failed.md)
- [`US-0109`: Get a failed provider back within minutes](../../user_stories/accepted/us-0109-get-a-failed-provider-back-within-minutes.md)
- [`US-0110`: Hear when one provider keeps failing](../../user_stories/accepted/us-0110-hear-when-one-provider-keeps-failing.md)

## Candidate Slices (filed on acceptance, 2026-12-28)

SPIKE-0106 graduated into ADR-0033 and TASK-0107 to TASK-0110 (Group W). It corrects one claim above: the 15-minute alert poller kept checking alerts through the 16:00 blip, so only the hourly `nws-alerts` ledger row failed. The catch-up runs at :05, not "about 10 minutes later", to keep the hourly cadence (ADR-0033 §4). The alarm is a message from the collector to the monitoring topic, not a CloudWatch alarm per provider.

### As proposed

- **SPIKE: retry policy, budgets and the error taxonomy** (spike): the retry and backoff per provider within Lambda time limits, `Retry-After`, the catch-up schedule, and the ledger columns. Write an ADR.
- **Retry transient errors in the provider transport** (task): one shared `httpx` transport with classified retries, used by every adapter.
- **Classify failures in the ledger and show "recovered" in the coverage grid** (task): a migration for `error_class`, `http_status` and `attempts`.
- **Catch up failed providers, and alarm on three in a row** (task): the catch-up invocation and the consecutive-failure alarm.
