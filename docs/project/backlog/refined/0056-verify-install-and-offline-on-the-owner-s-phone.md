---
id: 'TASK-0056'
title: "Verify install and offline launch on the owner's phone"
status: Refined
created: 2026-12-25
target_bc: web
target_release: M7
slice_type: chore
persona: "Quinn"
expected_lines: 60
dependencies:
  - TASK-0053
  - TASK-0055
governing_adrs:
  - ADR-0026
governing_prds:
  - PRD-0005
governing_stories:
  - US-0020
mutation_scope: []
---

# TASK-0056: Verify install and offline launch on the owner's phone

## Summary
The one TASK-0020 outcome no automated test can reach is a real install through the sign-in gate on a real phone. It runs after the CSP (TASK-0053) and the cache change (TASK-0055), so it checks the final headers.

**The owner's checklist** (results go in this task's completion evidence, with no screenshots that show data):
1. Signed in, iPhone Safari: **Share → Add to Home Screen**. The icon shows the sun over waves, and it opens full screen.
2. Android Chrome (if available): **Install app**. The maskable icon is not clipped.
3. Open the installed app once online. Then turn on airplane mode, close the app fully, and reopen it. "Offline · showing data from HH:MM" shows over the last data.
4. Turn airplane mode off. The notice clears within a minute.
5. Sign out, go offline, and reopen. No weather shows, only "Service unavailable".

**Claude's part:**
- Turn any failure into a fix in this task.
- If the manifest or icons fail through the gate, file the fallback: an upstream `viewerGate` public-path option for `/manifest.webmanifest` and `/icons/*`. Those files reveal nothing about the house.
- Add an "Install on your phone" check to the how-to.

## Problem Statement & Context
TASK-0020 relied on `crossorigin="use-credentials"` for the manifest behind the gate, and on the page's own cookie for the icons. Both are browser behaviours that Playwright on desktop Chromium cannot show for iOS Safari's Add to Home Screen.

- Governing PRD: [`PRD-0005: Now and Next Dashboard`](../../product/accepted/prd-0005-now-and-next-dashboard.md)
- Governing story: [`US-0020`](../../user_stories/accepted/us-0020-make-the-dashboard-an-installable-pwa-with-offline.md)
- Persona: Quinn

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Installed app opens offline
  Given the owner installed the app on their phone and opened it once online
  When they reopen it in airplane mode
  Then the last data renders under the offline notice
```

```gherkin
Scenario: Signed out leaves nothing offline
  Given the owner signed out
  When they reopen the app in airplane mode
  Then no weather renders
```

## Mutation Testing Scope
- Not applicable (manual device verification).

## Hypothesis Invariant Properties
- Not applicable.

## Scope & Architectural Invariants
- Target: verification, plus any fix it finds.
- Estimated Implementation Diff: about 60 lines, docs and any fix.
- Needs the owner's phone; this cannot be done by Claude.

## Research Notes
- iOS uses `apple-touch-icon` (180 px, full bleed) for the home screen icon, and Safari reads the manifest for `display: standalone`. Chrome uses the maskable 512.
