---
id: 'TASK-0054'
title: "Upstream platform-ci: revalidate named static files on every load"
status: Complete
prs: ["platform-ci#11"]
created: 2026-12-25
target_bc: infra
target_release: M7
slice_type: upstream
persona: "Dev"
expected_lines: 90
dependencies: []
governing_adrs:
  - ADR-0017
  - ADR-0025
governing_prds:
  - PRD-0002
governing_stories:
  - US-0054
mutation_scope: []
---

# TASK-0054: Upstream platform-ci: revalidate named static files on every load

## Summary
Upstream, in `srmccray/platform-ci`: a new `static-revalidate-paths` input on `reusable-deploy-serverless.yml`, a space-separated list of paths relative to `static-dir` (globs allowed). Those files are excluded from the immutable `aws s3 sync` and uploaded afterwards with `Cache-Control: no-cache`, the same way `index.html` already is. When the input is empty, the workflow behaves exactly as it does today.

The upstream workflow test asserts the generated commands for both an empty and a non-empty list. Release `v0.6.0`. Local adoption is TASK-0055.

## Problem Statement & Context
The deploy syncs every static file except `index.html` as `public, max-age=31536000, immutable`. Hashed `/assets/*` files should be. But `/manifest.webmanifest` and `/icons/*` keep their names, so a changed icon or manifest can stay stale in a browser for a year (`hosting.md`, TASK-0020). `/sw.js` is safe only because browsers skip the HTTP cache for worker update checks.

- Governing PRD: [`PRD-0002: Low-Cost Serverless Hosting at weather.stephenmccray.com`](../../product/accepted/prd-0002-low-cost-serverless-hosting-at-weather-stephenmccray-com.md)
- Governing story: [`US-0054`](../../user_stories/accepted/us-0054-upstream-platform-ci-revalidate-named-static-files.md)
- Persona: Dev

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified in the upstream repository through its public construct or workflow inputs (synthesized templates and assertions there), released as a tag, and consumed here only by a 40-character SHA pin (ADR-0017, ADR-0025).
2. The upstream repository's own tests and SpecOps checks pass; nothing is copied into this repository.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated in both repositories as listed above.

## Acceptance Criteria

```gherkin
Scenario: Named files revalidate
  Given static-revalidate-paths "sw.js manifest.webmanifest icons/*"
  When the deploy job runs
  Then those files are uploaded with no-cache and every other file stays immutable
```

```gherkin
Scenario: Default unchanged
  Given no static-revalidate-paths
  When the deploy job runs
  Then the sync and index.html commands are identical to v0.5.0
```

## Mutation Testing Scope
- Upstream workflow; covered by the upstream workflow tests. No Mutmut target here.

## Hypothesis Invariant Properties
- Not applicable (workflow configuration).

## Scope & Architectural Invariants
- Target: `srmccray/platform-ci`, released as `v0.6.0`. This repository only bumps the pin (TASK-0055).
- Estimated Implementation Diff upstream: about 90 lines.

## Research Notes
- `v0.5.0` (`0a5310c`), line 258, syncs with `--exclude "index.html" ${{ inputs.static-exclude-args }} --cache-control "public,max-age=31536000,immutable"`. Line 259 uploads `index.html` with `public,max-age=300`. Every deploy invalidates `/*`, so only browser caches are affected.

## Completion Evidence (2026-12-27)

Done upstream in `srmccray/platform-ci`:

- **Refine and merge.** Refined in platform-ci #10 and merged in #11. Released as v0.6.0 (`9cfeb0efaf3af5789a66cc17976f6e37a2e2a0eb`), and closed in platform-ci #12.
- **What it adds.** The `static-revalidate-paths` input on `reusable-deploy-serverless.yml`. Named paths are left out of the immutable sync, then copied with `Cache-Control: no-cache`.
- **Tests.** `tests/test_static_revalidate.py` runs the step script against a stub `aws`.
- **Pin.** Bumped here by the auto-merged pin PR #70.
