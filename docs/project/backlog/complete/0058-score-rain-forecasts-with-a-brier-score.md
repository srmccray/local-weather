---
id: 'TASK-0058'
title: "Score rain forecasts with a Brier score"
status: Complete
prs: ["#75"]
created: 2026-12-25
target_bc: analytics
target_release: M8
slice_type: feat
persona: "Wren"
expected_lines: 240
dependencies:
  - TASK-0057
governing_adrs:
  - ADR-0014
  - ADR-0006
  - ADR-0009
governing_prds:
  - PRD-0008
governing_stories:
  - US-0058
mutation_scope:
  - src/analytics/rain_verification.py
---

# TASK-0058: Score rain forecasts with a Brier score

## Summary
Score rain chance the way forecasters are scored. For each forecast hour with a probability of precipitation, take the PoP p as a fraction and the outcome o, which is 1 when the matched hour's `precip_last_hour_mm >= 0.25` (a measurable 0.01 in) and 0 otherwise. The Brier score is the mean of (p - o)^2 per source, model and lead (24, 48, 72 h).

- `src/analytics/rain_verification.py`, pure:
  - `brier(pairs)`
  - `climatology(outcomes)`: the base rate's own Brier score
  - `skill = 1 - brier / climatology`, so "better than guessing the usual chance" reads as positive
  - a cell needs `n >= 24` and at least 3 wet hours, else it is `pending`
- Sources without a PoP field are left out and listed under `not_scored`. Hours whose observation has no precipitation report are skipped and counted.
- `verification.json` and `GET /api/v1/verification` gain `rain` rows (`brier`, `skill`, `n`, `wet`, `rank` or `pending`). The same nightly job (TASK-0057) computes them.

**Docs:** `verification.md` (Brier, skill, the 0.25 mm threshold).

## Problem Statement & Context
Forecast versions have been stored since TASK-0012 and TASK-0049 (NWS, and Open-Meteo `best_match`, `gfs_hrrr`, `ecmwf_ifs025` and `gem_hrdps_continental`). Vintages older than 30 days are pruned to the verification leads {6, 12, 24, 48, 72, 120, 168} h (TASK-0034). Our own hourly observations arrive every hour. Nothing scores the forecasts yet (PRD-0008).

- Governing PRD: [`PRD-0008: Forecast Verification`](../../product/accepted/prd-0008-forecast-verification.md)
- Governing story: [`US-0058`](../../user_stories/accepted/us-0058-score-rain-forecasts-with-a-brier-score.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Brier score per source and lead
  Given recorded PoP vintages and the hourly precipitation they verify against
  When the verify job runs
  Then verification.json has Brier score and skill at 24, 48 and 72 h, matching hand-computed values
```

```gherkin
Scenario: A dry spell is pending, not perfect
  Given 40 matched hours with no rain
  When the verify job runs
  Then the rain cells are pending because fewer than 3 hours were wet
```

## Mutation Testing Scope
- Target module: `src/analytics/rain_verification.py`, at >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- 0 <= Brier <= 1 for any probabilities in [0, 1].
- A perfect forecast (p = o) scores 0. Forecasting the base rate gives a skill of 0.

## Scope & Architectural Invariants
- Target Bounded Context: `analytics`.
- Estimated Implementation Diff: about 240 lines.
- Same table and job as TASK-0057 (metric `brier`/`skill`). No migration beyond `0011`.
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- Which stored sources carry PoP must be read from `VALUE_FIELDS` and the vintage normalizers at build time. NWS gridpoints carry `probabilityOfPrecipitation`, and Open-Meteo `precipitation_probability` exists only for some models. Rows lacking it go to `not_scored`.

## Completion Evidence (2026-12-27)

Shipped in #75 (`feat(analytics): score rain forecasts with a Brier score`).

- **Prod run** (the same 2026-12-28 run): 3 rain pairs and 3 pending rain cells. `rain_not_scored` lists open-meteo `gem_hrdps_continental`, which has no PoP, and 35 hours were skipped for lack of a rain report.
- **Tests.**
  - BDD: Brier and skill match the hand-computed values at 24, 48 and 72 h; a 40-hour dry spell is pending with `skill: null`.
  - Properties: 0 ≤ Brier ≤ 1; a perfect forecast scores 0; the base rate has no skill.
  - Mutation score: 160/160 on `analytics/rain_verification.py`.
