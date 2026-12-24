---
id: 'TASK-0023'
title: "Add an animated radar loop centred on Whidbey Island"
status: Proposed
created: 2026-12-24
target_bc: web
target_release: M5
slice_type: feat
persona: "Wren"
expected_lines: 300
dependencies:
  - TASK-0003
governing_adrs:
  - ADR-0016
  - ADR-0020
governing_prds:
  - PRD-0006
governing_stories:
  - US-0023
mutation_scope:
  - web/src/radar/frames.ts
---

# TASK-0023: Add an animated radar loop centred on Whidbey Island

## Summary
A lightweight tile map (one approved dependency, ADR amendment required) showing the last 2 hours of RainViewer radar frames over the KATX area, with play/pause and frame times, plus attribution.

## Problem Statement & Context
KATX (Camano Island) is a few kilometres away, so local radar coverage is excellent. RainViewer's free tier serves past frames only; NWS/IEM tiles are an alternative.

- Governing PRD: [`PRD-0006: Coast and Sky`](../../product/accepted/prd-0006-coast-and-sky.md)
- Governing story: [`US-0023`](../../user_stories/accepted/us-0023-add-an-animated-radar-loop-centred-on-whidbey-isla.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Radar loop plays recent frames
  Given the RainViewer frame index fixture
  When the user presses play
  Then frames advance oldest to newest with their times shown

Scenario: Radar respects reduced motion
  Given the OS prefers reduced motion
  When the radar card renders
  Then the latest frame is shown paused
```

## Mutation Testing Scope
- Target module: `web/src/radar/frames.ts`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Frame ordering is strictly increasing for any frame index.

## Scope & Architectural Invariants
- Target Bounded Context: `web` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 300
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
