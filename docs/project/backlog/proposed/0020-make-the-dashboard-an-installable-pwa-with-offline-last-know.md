---
id: 'TASK-0020'
title: "Make the dashboard an installable PWA with offline last-known snapshot"
status: Proposed
created: 2026-12-24
target_bc: web
target_release: M4
slice_type: feat
persona: "Quinn"
expected_lines: 300
dependencies:
  - TASK-0017
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0005
governing_stories:
  - US-0020
mutation_scope:
  - web/src/offline/snapshot.ts
---

# TASK-0020: Make the dashboard an installable PWA with offline last-known snapshot

## Summary
Web app manifest, icons, a service worker that caches the shell and the last `/now`, `/forecast/hourly` and `/alerts` responses, cold-wake skeletons, and an `Offline · showing data from 07:40` notice.

## Problem Statement & Context
The app will be glanced at on a phone; a Lambda cold start plus a database wake should never show a blank screen.

- Governing PRD: [`PRD-0005: Now and Next Dashboard`](../../product/accepted/prd-0005-now-and-next-dashboard.md)
- Governing story: [`US-0020`](../../user_stories/accepted/us-0020-make-the-dashboard-an-installable-pwa-with-offline.md)
- Persona: Quinn

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Offline launch shows the last snapshot
  Given the dashboard was loaded once online
  When the browser goes offline and reloads
  Then the last snapshot renders with an offline notice and its timestamp

Scenario: Cold wake shows skeletons, not blanks
  Given the API responds after 2 seconds
  When the dashboard loads
  Then skeleton placeholders render within 100 ms and are replaced on response
```

## Mutation Testing Scope
- Target module: `web/src/offline/snapshot.ts`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Snapshot serialization round-trips any valid response body.

## Scope & Architectural Invariants
- Target Bounded Context: `web` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 300
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
