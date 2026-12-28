---
id: 'TASK-0050'
title: "Prefer modelled history over a partial observed day"
status: Complete
prs: ["#72"]
created: 2026-12-25
target_bc: almanac
target_release: M7
slice_type: fix
persona: "Wren"
expected_lines: 120
dependencies:
  - TASK-0025
governing_adrs:
  - ADR-0022
  - ADR-0006
  - ADR-0009
governing_prds:
  - PRD-0007
governing_stories:
  - US-0050
mutation_scope:
  - src/almanac/history_days.py
---

# TASK-0050: Prefer modelled history over a partial observed day

## Summary
A day's own rollup wins the history source rule only when it covers at least `MIN_HOURS` (18) hourly samples. Otherwise, the day falls back to the next source, as if the rollup were missing:
- **Temperature and gust** fall back to ERA5, then Coupeville.
- **Rain** follows the same rule after CoCoRaHS Greenbank, which stays first.

A partial rollup is still stored, so it can win once later reports fill the day, and it is still shown when nothing else covers the day. In that case its `sources.temperature` (and `precip`) label is `kind: "partial"`, with `hours`. The calendar drawer says "observed at KPAE, 7 of 24 hours". The hero's "today so far" is unchanged, because it reads `now.json`, not history.

- `almanac.history_days`: `usable(record)` is true for any non-`nws-observed` record, and for `nws-observed` only when `hours >= MIN_HOURS`. `day_doc` picks the first usable record per value, then the first partial one as a last resort.
- `SourceLabel` (`composition/history_api.py`, `readModels.ts`) gains an optional `hours`, and `kind` gains `partial`.
- **Today is the exception.** It is always partial until the evening, so `climate.json`'s `observed` (TASK-0026) keeps using today's rollup as "so far", and the hero chip stays. It adds `observed.hours`, and `new_record` is reported only once the rollup's high exceeds the record, which can only rise as the day goes on. The fallback applies to past days, and to the calendar's today cell.

**Docs:** `collector.md` (the source rule), `api-endpoints.md` (`kind: partial`), the how-to "The last year".

## Problem Statement & Context
Observations started at 2026-12-25 00:00 UTC, which is 16:00 local on Dec 24. In prod, `history.json` now shows Dec 24 as "observed at KPAE", 5.0/4.0 C, from 8 evening hours. The ERA5 day (once it arrives) or Coupeville's normal would be more truthful. The same thing happens after any outage that drops part of a day. Found while closing TASK-0025.

- Governing PRD: [`PRD-0007: History, Climate and Almanac`](../../product/accepted/prd-0007-history-climate-and-almanac.md)
- Governing story: [`US-0050`](../../user_stories/accepted/us-0050-prefer-modelled-history-over-a-partial-observed-da.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: A partial observed day yields to ERA5
  Given an ERA5 day and an nws-observed rollup of 8 hours for the same local day
  When the owner calls `GET /api/v1/history/days`
  Then the day's temperature comes from ERA5 labelled modelled
```

```gherkin
Scenario: A partial day is shown only as a last resort
  Given an nws-observed rollup of 8 hours and no other record for that day
  When the history read model is published
  Then the day's temperature source is labelled partial with 8 hours
```

```gherkin
Scenario: A full observed day still wins
  Given an ERA5 day and an nws-observed rollup of 23 hours for the spring DST day
  When the owner calls `GET /api/v1/history/days`
  Then the day's temperature comes from nws-observed
```

```gherkin
Scenario: Today still compares so far
  Given today's rollup covers 6 hours
  When climate.json is published
  Then observed carries the rollup with hours 6 and the departures are computed from it
```

## Mutation Testing Scope
- Target module: `src/almanac/history_days.py`, at >=80% under Mutmut (ADR-0009). It is 93% today. The 17/18-hour boundary and the last-resort fallback need tests that kill their mutants.

## Hypothesis Invariant Properties
- For any set of records for a day, the chosen temperature source is never a partial `nws-observed` while a usable record exists.
- Adding hours to a rollup never moves the choice away from `nws-observed` once it reaches `MIN_HOURS`.

## Scope & Architectural Invariants
- Target Bounded Context: `almanac`, with labels in `composition` and `web`.
- Estimated Implementation Diff: about 120 lines.
- No migration. `hours` is already stored (migration `0010`).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- Prod 2026-12-25: `history.json` has `2026-12-24` with `nws-observed`/KPAE; `daily_history` holds its `hours`. ERA5 runs about 5 days behind, so Dec 24 gets an ERA5 row around Dec 29–30 and then switches over without a backfill.

## Completion Evidence (2026-12-27)

Shipped in #72 (`feat(almanac): prefer modelled history over a partial observed day`), deployed at 78e1c86.

- **Prod.** `history.json` at 2026-12-28 04:33 UTC labels 2026-12-24 as `partial` with 6 hours. That is the day the collector started, so it has fewer than 18 observed hours. Earlier days stay `modelled`, and complete days stay `observed`.
- **Tests.**
  - `tests/test_history_days_properties.py`: a day is usable at 18 hours or more, and the first usable record wins over a partial one.
  - The BDD scenarios now label the 5-hour KNUW fixture as partial.
  - Mutation score: 110/110 on `almanac/history_days.py`.
