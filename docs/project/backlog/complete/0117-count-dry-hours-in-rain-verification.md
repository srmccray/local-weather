---
id: 'TASK-0117'
title: "Count dry hours in rain verification"
status: Complete
prs: ["#103"]
created: 2026-12-28
target_bc: analytics
target_release: M18
slice_type: fix
persona: "Dev"
expected_lines: 160
dependencies:
  - SPIKE-0116
governing_adrs:
  - ADR-0035
  - ADR-0020
  - ADR-0009
governing_prds:
  - PRD-0019
governing_stories:
  - US-0117
mutation_scope:
  - src/analytics/rain_verification.py
---

# TASK-0117: Count dry hours in rain verification

## Summary
Rain verification pairs an hour only when the observation carries a precipitation report, and dry hours rarely do (SPIKE-0116). The fix:

- **A station list.** `PRECIP_SENSOR_STATIONS` names the stations whose routine hourly report omits precipitation when none fell. Start with the ASOS airports KPAE and KNUW, after checking the recorded NWS fixtures and the station metadata. CWOP C1035 and AWOS K0S9 stay out unless the check shows otherwise.
- **The rule.** For those stations, a routine report with `precipitation_last_hour_mm` of `None` counts as 0 mm. Other stations' `None` stays "not reported" and is counted in `rain_skipped_hours`.
- **The card.** The verification card's rain section states the rule in one line.

**Docs:** the verification explanation's rain section.

## Problem Statement & Context
- Over 3 days KPAE carried a precipitation report in 26 of 318 observations, and K0S9 in 3 of 158, all of them wet.
- As a result each rain cell is mostly wet hours, n is 0 or 1, and NWS has no rain row at all.

## Definition of Done (Blackbox Frontdoor TDD)
- pytest-bdd through the verify job with recorded observations:
  - A dry routine KPAE hour is scored as dry.
  - A K0S9 hour without a report is skipped and counted.
  - The NWS rain row appears once it has pairs.
- Hypothesis: the counted hours equal the hours from sensor stations plus the reported hours from the rest, and no hour is both scored and skipped.

## Acceptance Criteria

```gherkin
Scenario: A dry hour counts
  Given a routine KPAE report with no precipitation group
  And a forecast of 30 % for that hour, issued 24 h before
  When the nightly verification runs
  Then that hour is scored as dry
```

## Mutation Testing Scope
- `src/analytics/rain_verification.py` at 80% or more (ADR-0009).

## Hypothesis Invariant Properties
- `scored + skipped` equals the PoP hours at a scored lead with an observation; a sensor station's hour is never skipped.

## Scope & Architectural Invariants
- Target Bounded Context: `analytics`.
- Estimated Implementation Diff: about 160 lines.
- No new dependencies (ADR-0016). No live network in tests (ADR-0020).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0116](../complete/0116-spike-choose-a-forecast-source-per-variable-from-the-scores.md) §Findings.

## Completion Evidence (2026-12-29)

- **Merged:** #103 (b852ff1).
- **Deployed:** 2026-12-29 05:02 UTC, Deploy workflow success.
- **Tests:** `routine_dry` and `hourly_rain` are covered by Hypothesis, and the rain verification BDD scores dry hours. Mutation testing killed 665 of 693.
