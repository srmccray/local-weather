---
id: 'TASK-0033'
title: "Poll NWS alerts every 15 minutes without waking the database"
status: Complete
prs: ["#37", "#38"]
created: 2026-12-24
target_bc: forecasts
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 240
dependencies:
  - TASK-0013
  - TASK-0031
governing_adrs:
  - ADR-0018
  - ADR-0024
  - ADR-0019
  - ADR-0020
  - ADR-0026
governing_prds:
  - PRD-0004
governing_stories:
  - US-0033
mutation_scope:
  - src/forecasts/alert_diff.py
---

# TASK-0033: Poll NWS alerts every 15 minutes without waking the database

## Summary
A second schedule runs a lightweight `alerts` job every 15 minutes. It fetches the alert feed (TASK-0013) and computes the active-set digest without the database. It writes to Neon and republishes `alerts.json` only when that digest differs from the published one. Most polls change nothing and never open a database connection.

**No conditional GET** (verified 2026-12-25): `/alerts/active` returns a weak `ETag`, but `If-None-Match` still answers `200` with `Cache-Control: max-age=5`. Change detection is therefore local:
1. Fetch the feed and parse it with the TASK-0013 normalizer.
2. Compute `digest` over the feed's active set. Without the database there is no history, so the poller takes the fetched set as the latest fetch at `now`.
3. Read the published digest:
   - **Fast path:** the warm container's memory (`PublishedDigest`).
   - **Otherwise:** `alerts.json` read back through the sink. `ReadModelSink.read(name)` returns `None` when the file is missing.
4. If the two digests match, stop. No database session, no archive object and no publish.
5. Otherwise open the database once:
   - `AlertStore.record` the alerts
   - write the ledger as `nws-alerts`
   - archive the raw payload under `raw/nws-alerts/`
   - render and publish `alerts.json` alone, then invalidate only `/data/alerts.json`

**Domain** (`src/forecasts/alert_diff.py`, pure): `diff(published_ids, current_ids) -> AlertDiff(added, removed)`, plus `changed(published_digest, current_digest)`. Both are used for the run summary.

**Job and schedule**
- `alerts` is registered in `composition.jobs`.
- A third `createScheduledInvocation` in WeatherStack: `rate(15 minutes)`, payload `{"job": "alerts"}`, the same enable flag.
- `nws-alerts` leaves the hourly `SOURCES`, because the poller now owns it. Its freshness window becomes 45 minutes.

**Infra:** the Lambda role gains `s3:GetObject` on the site bucket's `data/*`, so the poller can read the published digest. The invalidation statement already covers the distribution.

**Cost:** 96 invocations a day, each about 1 s with no Neon connection. Neon wakes only when the alert set changes, a few times a week. `alerts.json` stays behind the sign-in gate (ADR-0026).

**Docs:** `collector.md` (the poller), `hosting.md` (the third schedule, `GetObject`).

## Problem Statement & Context
This keeps alert freshness at 15 minutes while database wakes stay near 24 a day (ADR-0018). An hourly-only alert check could leave a new Coastal Flood Warning unseen for up to an hour.

- Governing PRD: [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0033`](../../user_stories/accepted/us-0033-poll-nws-alerts-every-15-minutes-without-waking-th.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the `alerts` job, the published read models and CDK assertions, with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, property and CDK tests pass.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Unchanged alerts cause no database work
  Given alerts.json was published from the current feed
  When the poller runs with a database URL that cannot be reached
  Then it succeeds with "unchanged", and alerts.json and the archive are untouched
```

```gherkin
Scenario: A new advisory is published within one poll
  Given a new Coastal Flood Advisory appears in the feed
  When the poller runs
  Then the alert is stored, alerts.json is republished with it, and only /data/alerts.json is invalidated
```

```gherkin
Scenario: An expired advisory is removed within one poll
  Given a published advisory has dropped out of the feed
  When the poller runs
  Then alerts.json lists no alerts and the run summary reports it as removed
```

```gherkin
Scenario: The poll schedule exists
  Given the synthesized stack
  Then a rate(15 minutes) schedule invokes the live alias with {"job": "alerts"}, and the role may read data/* in the site bucket
```

## Mutation Testing Scope
- Target module: `src/forecasts/alert_diff.py`, at >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Diffing is symmetric: `diff(a, b)` adds exactly what `diff(b, a)` removes.
- `diff(a, a)` is empty for any `a`.

## Scope & Architectural Invariants
- Target bounded context: `forecasts`, plus the job, the sink `read`, and the WeatherStack schedule and grant.
- estimated_lines: 240.
- Touched source files stay strictly under 500 lines (ADR-0002).

## Completion Evidence (2026-12-25)

Shipped in #37, with the IAM fix #38.

- **Prod:** `local-weather-alerts` is `ENABLED` at `rate(15 minutes)`.
  - After #38, the first invocation returned `published` with 5 added ids.
  - The next returned `unchanged`, with no database connection and nothing published.
- **Incident (fixed in #38):** after #37, every poll failed. `alerts.json` did not exist yet, and without `s3:ListBucket` S3 reports a missing key as `AccessDenied`, not `NoSuchKey`. #38 grants `ListBucket` on the site bucket, with a CDK assertion. A prefix condition is impossible, because GetObject carries no `s3:prefix` key.
- **Tests:** 4 BDD scenarios through `poll_alerts`. The unchanged warm and cold cases run against an unreachable database URL, and the others cover a new advisory (only `/data/alerts.json` invalidated) and an expired advisory. There are also diff symmetry properties.
- **Mutation:** `forecasts/alert_diff.py` killed 14 of 14 mutants (100%).
- **Changes from the refinement:** `nws-alerts` stays an hourly collector source. A quiet poll writes nothing, so without the hourly write alert freshness would go stale.
