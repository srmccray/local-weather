---
id: 'TASK-0055'
title: "Serve the PWA manifest, icons and worker without long-lived caching"
status: Complete
prs: ["#72"]
created: 2026-12-25
target_bc: web
target_release: M7
slice_type: chore
persona: "Quinn"
expected_lines: 40
dependencies:
  - TASK-0054
governing_adrs:
  - ADR-0017
  - ADR-0025
governing_prds:
  - PRD-0005
governing_stories:
  - US-0055
mutation_scope: []
---

# TASK-0055: Serve the PWA manifest, icons and worker without long-lived caching

## Summary
Bump the platform-ci pin to `v0.6.0`'s 40-character SHA, and set `static-revalidate-paths: "sw.js manifest.webmanifest icons/*"` in `deploy.yml`. After that, a changed icon needs no rename. `hosting.md` drops the "rename to change" rule from TASK-0020 and documents the input instead.

Prod evidence: `aws s3api head-object` shows `no-cache` on the three paths and `immutable` on `/assets/*`.

## Problem Statement & Context
TASK-0020 shipped the manifest and icons under the deploy's year-long immutable caching, with a documented "rename to change" rule. TASK-0054 adds the upstream input that removes it.

- Governing PRD: [`PRD-0005: Now and Next Dashboard`](../../product/accepted/prd-0005-now-and-next-dashboard.md)
- Governing story: [`US-0055`](../../user_stories/accepted/us-0055-serve-the-pwa-manifest-icons-and-worker-without-lo.md)
- Persona: Quinn

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Worker, manifest and icons revalidate in prod
  Given the deploy from this task
  When the site bucket objects are inspected
  Then sw.js, manifest.webmanifest and icons/* are no-cache and assets/* stay immutable
```

## Mutation Testing Scope
- No code. Workflow configuration and a pin bump, verified in prod.

## Hypothesis Invariant Properties
- Not applicable.

## Scope & Architectural Invariants
- Target: `.github/workflows/deploy.yml` and `canary.yml` (if the canary pins the same workflow), plus docs.
- Estimated Implementation Diff: about 40 lines.
- Pin by SHA only (ADR-0025).

## Research Notes
- Site bucket, 2026-12-25 (after #56): `sw.js`, `manifest.webmanifest` and all `icons/*` are `public,max-age=31536000,immutable`; `index.html` is `public,max-age=300`.

## Completion Evidence (2026-12-27)

Shipped in #72 (`deploy.yml` sets `static-revalidate-paths: "sw.js manifest.webmanifest icons/*"`).

**Prod S3 metadata after the deploy:**
- `sw.js`, `manifest.webmanifest` and `icons/*` are `no-cache`.
- `index.html` is `public, max-age=300`.
- Hashed assets stay immutable.

The owner's phone check is still TASK-0056.
