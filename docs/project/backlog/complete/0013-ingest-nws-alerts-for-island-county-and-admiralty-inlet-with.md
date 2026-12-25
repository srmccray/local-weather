---
id: 'TASK-0013'
title: "Ingest NWS alerts for Island County and Admiralty Inlet with history"
status: Complete
prs: ["#37"]
created: 2026-12-24
target_bc: forecasts
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 340
dependencies:
  - TASK-0009
  - TASK-0011
  - TASK-0031
governing_adrs:
  - ADR-0020
  - ADR-0023
  - ADR-0026
governing_prds:
  - PRD-0004
governing_stories:
  - US-0013
mutation_scope:
  - src/forecasts/alerts.py
---

# TASK-0013: Ingest NWS alerts for Island County and the nearby waters, with history

## Summary
Each collector run fetches the active alerts for Greenbank's zones in one request. It stores every alert by its CAP `id`, including supersession, and serves the active set and the history to the owner. It also publishes `alerts.json` beside the other read models; that document moved here from TASK-0031.

**Zones** (verified 2026-12-25 with `/points` and `/zones?type=marine&point=…`):

| Zone | What it covers |
|---|---|
| `WAZ333` | Island County land zone |
| `WAC029` | Island County |
| `PZZ133` | Northern Inland Waters, including Saratoga Passage and Holmes Harbor on the east shore |
| `PZZ134` | Admiralty Inlet, on the west shore |
| `WAZ653` | The fire-weather zone, which carries red flag warnings |

`/alerts/active?zone=WAZ333,WAC029,PZZ133,PZZ134,WAZ653` returns all five in one `200`.

**Provider** (`providers.nws`, `providers.nws_normalize`)
- `NwsAdapter.active_alerts(zones)` takes a tuple of zones.
- `Alert` gains `references: tuple[str, ...]`, the CAP ids this message updates or cancels.
- `FixtureTransport` serves the multi-zone request from `alerts_active.json`. That fixture is recorded from the existing `alerts_WAZ333.json` (an Update of a Coastal Flood Advisory that references the original), plus a Special Weather Statement.

**Domain** (`src/forecasts/alerts.py`, pure)
- `StoredAlert` is the provider `Alert` plus `first_seen_at` and `last_seen_at`.
- `significance_rank`, from the event name's NWS significance: Warning, then Watch, then Advisory, then anything else (Statements). CAP severity alone would misorder a banner. In the recorded feed a Special Weather Statement is `Moderate` while the Coastal Flood Advisory is `Minor`.
- `severity_rank`: Extreme, Severe, Moderate, Minor, then Unknown.
- `ordered(alerts)`: by significance, then severity, then `onset` (null last), then `sent` descending, then `id`. That is a total order.
- `active(alerts, latest_fetch, now)`. NWS's active feed is the source of truth, so an alert is active when all of these hold:
  - it was seen in the latest successful fetch (`last_seen_at == latest_fetch`)
  - its `message_type` is not `Cancel`
  - no other alert in that fetch references it
  - its `ends` (or `expires` when `ends` is null) is still in the future
- `digest(alerts)`: a SHA-256 over the sorted `(id, sent, message_type)` of the active set. TASK-0033 compares digests.

**Store** (`src/forecasts/alert_store.py`)
- `alerts` table (migration `0004`): `id` (CAP id, primary key), `event`, `severity`, `urgency`, `certainty`, `status`, `message_type`, `headline`, `description`, `instruction`, `area`, `zones` (JSON), `references` (JSON), `sent`, `effective`, `onset`, `expires`, `ends`, `first_seen_at`, `last_seen_at`.
- `AlertStore.record(alerts, fetched_at)` upserts by `id`. Content is immutable per CAP id, so only `last_seen_at` changes. It returns the number inserted.
- `latest_fetch()`, `history(since, limit)`.
- History is kept forever. Alerts are a few kB a day.

**Collector:** a new `nws-alerts` source with a 1 h cadence. TASK-0033 adds the 15-minute poller. Raw payloads are archived under `raw/nws-alerts/`. Freshness uses the newest `last_seen_at`, so "fresh" means the feed was read recently, even when it is empty.

**API** (owner-only, ADR-0026):
- `GET /api/v1/alerts?active=true` returns the active set in `ordered` order. Each alert has `id`, `event`, `severity`, `urgency`, `certainty`, `headline`, `description`, `instruction`, `area`, `zones`, `sent`, `onset`, `ends`, `expires`, `message_type` and `references`.
- `GET /api/v1/alerts?active=false&since=` returns the history, newest `sent` first, with `limit` up to 500.

**Read model:** `alerts.json` (schema 1, the same envelope as TASK-0031) holds `digest` and `alerts`, the active set in order. It is rendered and published with the other three files.

**Docs:** `docs/reference/api-endpoints.md`, `collector.md` (source, zones, read model) and `providers.md` (fixture).

## Problem Statement & Context
The hazards that matter most for a Whidbey home are:
- Coastal Flood Advisories and Watches during king tides
- wind advisories
- winter weather statements
- red flag warnings in the summer

A Coastal Flood Advisory was active while this backlog was written.

- Governing PRD: [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0013`](../../user_stories/accepted/us-0013-ingest-nws-alerts-for-island-county-and-admiralty.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through `collect()`, the HTTP routes and the published read models, with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD and property tests pass.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Active alerts are served in significance order
  Given the recorded feed with a Coastal Flood Watch, a Coastal Flood Advisory and a Special Weather Statement
  When the alerts source is collected and the owner calls `GET /api/v1/alerts?active=true`
  Then the watch is listed first and the advisory comes before the statement, each with its headline, onset and ends times
```

```gherkin
Scenario: Superseded alerts leave the active list
  Given an advisory that a later update references
  When the update is collected
  Then only the update is active, and the original is still in the history
```

```gherkin
Scenario: An alert that drops out of the feed is no longer active
  Given an advisory was collected
  When the next fetch no longer contains it
  Then the active list is empty, the history still has it, and alerts.json lists no alerts
```

```gherkin
Scenario: alerts.json is published with the other read models
  Given the recorded alert feed
  When a collector run writes rows
  Then alerts.json carries the active set in order and its digest, with the town point as its location
```

## Mutation Testing Scope
- Target module: `src/forecasts/alerts.py`, at >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Ordering is a total order that gives the same result for any permutation of the alerts, and a Warning always comes before a Watch, an Advisory or a Statement.
- The digest depends only on the active set: it ignores order, and it changes when an alert is added or removed.
- An alert referenced by another alert in the same fetch is never active.

## Scope & Architectural Invariants
- Target bounded context: `forecasts`, with the adapter change in `providers` and the source in `ingestion`.
- estimated_lines: 340.
- Touched source files stay strictly under 500 lines (ADR-0002). `providers/nws.py` gets only the zones parameter.

## Completion Evidence (2026-12-25)

Shipped in #37, with `deploy.yml` passing `migrations-dir` (platform-ci v0.4.0, #35). The deploy's "Run Alembic migrations via SSM" step ran migration 0004 without a manual dispatch, the first deploy to do so.

- **Prod:** the first poll stored and published the live Greenbank feed: a Coastal Flood Warning (Severe), two Gale Warnings, a Coastal Flood Advisory and a Special Weather Statement. `alerts.json` lists them in exactly that banner order (significance first, then severity).
- **Tests:** 4 BDD scenarios (significance order, supersession, an alert dropping out of an empty feed, `alerts.json`), plus properties for permutation-stable ordering and an order-independent digest.
- **Mutation:** `forecasts/alerts.py` killed 42 of 46 mutants (91%).
- **Changes from the refinement:**
  - An `alert_feed` row records every fetch, even an empty one, so an alert that drops out of an empty feed is no longer active. The planned `max(last_seen_at)` could not see an empty fetch.
  - An alert leaving the active set counts as `updated`, so `alerts.json` is republished even though nothing was inserted.
