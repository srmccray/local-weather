---
id: 'TASK-0112'
title: "Rebuild the profile menu in groups"
status: Complete
prs: ["#101"]
created: 2026-12-28
target_bc: web
target_release: M17
slice_type: feat
persona: "Quinn"
expected_lines: 220
dependencies:
  - SPIKE-0111
governing_adrs:
  - ADR-0034
  - ADR-0027
  - ADR-0003
governing_prds:
  - PRD-0018
governing_stories:
  - US-0112
mutation_scope: []
---

# TASK-0112: Rebuild the profile menu in groups

## Summary
The structure (ADR-0034 §1, §5):

- **Identity header.** The initial disc, "Signed in as" over the email, and the service status as one line (dot, "Service online · v0.1.0", or the error text). This replaces the floating chip in the panel; the header's own status chip is unchanged.
- **Display.** A `section` with an `h2`-level visible heading "Display", wrapping today's Units, Theme (with its hint) and Backdrop rows unchanged.
- **Destinations.** "Data explorer" as a full-width row at least 44 px tall, with a chevron.
- **Sign out.** After a divider: a quiet, left-aligned, secondary-coloured text button.
- **Dialog name.** The dialog keeps its name "Profile and settings", and the groups are labelled for screen readers.

**Docs:** the web-frontend reference row for the menu, and the how-to sections "Choose units and theme" and "Choose a backdrop".

## Problem Statement & Context
The menu has no hierarchy: the email is unlabelled, the status floats, and Sign out has the same weight as the settings (SPIKE-0111).

## Definition of Done (Blackbox Frontdoor TDD)
- Vitest (ProfileMenu.test.tsx): the groups in order, "Signed in as", the status line for online and error, and Sign out last.
- Playwright: keyboard Tab order follows the groups; axe passes with the menu open in both themes; the existing menu specs still pass.

## Acceptance Criteria

```gherkin
Scenario: The menu reads in groups
  Given I am signed in
  When I open the profile menu
  Then I see my email under "Signed in as" with the service status
  And a Display group with Units, Theme and Backdrop
  And Data explorer, then Sign out last
```

## Mutation Testing Scope
- None: no Python domain module (web only).

## Hypothesis Invariant Properties
- none; layout is checked in Vitest and Playwright.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 220 lines.
- No new dependencies (ADR-0016). No settings added or storage changed (PRD-0018).
- Tideline tokens only (ADR-0027); every custom property declared (the CSS invariant).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- [SPIKE-0111](../complete/0111-spike-how-other-apps-lay-out-account-and-settings-menus.md) and [ADR-0034](../../adrs/accepted/adr-0034-grouped-profile-menu-and-phone-sheet.md).

## Completion Evidence (2026-12-28)

Shipped in #101 (`feat(web): rebuild the profile menu in groups`). Deployed by the main-branch pipeline on 2026-12-28.

- **Layout.** An identity header, the labelled Display group, the Go to navigation, then a quiet Sign out.
- **Tests.** Vitest for the group order and the error status. Playwright axe with the menu open, day and night.
