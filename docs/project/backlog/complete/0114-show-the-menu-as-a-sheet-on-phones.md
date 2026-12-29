---
id: 'TASK-0114'
title: "Show the menu as a sheet on phones"
status: Complete
prs: ["#101"]
created: 2026-12-28
target_bc: web
target_release: M17
slice_type: feat
persona: "Wren"
expected_lines: 180
dependencies:
  - TASK-0113
governing_adrs:
  - ADR-0034
  - ADR-0003
governing_prds:
  - PRD-0018
governing_stories:
  - US-0114
mutation_scope: []
---

# TASK-0114: Show the menu as a sheet on phones

## Summary
The phone sheet (ADR-0034 §4):

- **Under 600 px** the panel becomes a bottom sheet: full width, top corners rounded, at most 85 dvh, scrolling inside with `overscroll-behavior: contain`.
- **A scrim.** The popover's `::backdrop`; in the `data-open` fallback, a scrim element. Tapping it closes the sheet.
- **A grab handle** at the top that is a real button named "Close".
- **Motion.** The sheet slides up under no-preference motion, and simply appears under reduced motion.
- **Unchanged.** Escape, outside tap and focus return to the avatar. Desktop keeps the anchored panel.

## Problem Statement & Context
On a phone the panel hangs from the header with no scrim and reads as a broken page. At 200 % text it is 1,053–1,201 px tall in an 860 px screen and cannot scroll (SPIKE-0111).

## Definition of Done (Blackbox Frontdoor TDD)
- Playwright (chromium-mobile and a 412 px desktop context):
  - The sheet sits at the bottom with a visible scrim.
  - A scrim tap closes it and focus returns to the avatar.
  - The Close handle closes it.
  - At 200 % text the sheet scrolls to Sign out.
  - axe passes in both themes.
  - Desktop is unchanged.

## Acceptance Criteria

```gherkin
Scenario: The menu opens as a sheet
  Given a 412 px phone
  When I open the profile menu
  Then it opens as a bottom sheet over a scrim
  And tapping the scrim closes it and returns focus to the avatar
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; behaviour is checked in Playwright.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 180 lines.
- No new dependencies (ADR-0016).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0111](../complete/0111-spike-how-other-apps-lay-out-account-and-settings-menus.md) (Material 3 and eBay Playbook sheets), and [ADR-0034](../../adrs/accepted/adr-0034-grouped-profile-menu-and-phone-sheet.md).

## Completion Evidence (2026-12-28)

Shipped in #101 (`feat(web): show the menu as a sheet on phones`). Deployed by the main-branch pipeline on 2026-12-28.

- **Sheet.** Under 600 px the menu is a bottom sheet with a real scrim and a Close handle.
- **Tests.** `e2e/profile-sheet.spec.ts` covers axe in both themes, a scrim tap that closes the sheet, returns focus and follows no link, the handle, and scrolling to Sign out at 200 % text.
- **Follow-up.** The desktop panel was not height-capped, which TASK-0120 found and fixed in #103.
