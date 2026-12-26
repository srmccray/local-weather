---
id: 'TASK-0061'
title: "Move theme, units and service status into a profile dropdown"
status: Proposed
created: 2026-12-25
target_bc: web
target_release: M4
slice_type: feat
persona: "Wren"
expected_lines: 260
dependencies:
  - SPIKE-0060
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0005
governing_stories: []
mutation_scope: []
---

# TASK-0061: Move theme, units and service status into a profile dropdown

## Summary
Replace the header's US/Metric toggle, System/Day/Night toggle, service chip, owner email and Sign out button with one avatar button, the owner's initial, on the right of the header.

The button opens a profile menu:
- **Owner:** their email.
- **Units:** a US/Metric segmented control.
- **Theme:** a System/Day/Night segmented control, with a "now: night (after civil dusk)" hint.
- **Service:** the existing status line, as a quiet row.
- **Sign out.**

How it works:
- **Platform:** built on the Popover API, placed with CSS anchor positioning, and falling back to fixed placement under the button.
- **Behaviour:** it closes on Escape, an outside click and focus leaving. Focus returns to the button, and the controls inside keep their `aria-pressed` buttons.
- **Phone layout:** a full-width sheet attached to the header.
- **Animation:** on open and close, it eases in over `--motion-quick` using an exit-presence hook, and appears instantly under reduced motion.
- **Header:** the title (one line, "Greenbank"), the "Whidbey Island" subtitle and the avatar.

This is the shape movie-ranking-v2's `TopNavBar` account popover proved out, written here with this app's tokens.

## Problem Statement & Context
From [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md): on a 412 px phone, the header's US/Metric toggle, System/Day/Night toggle, service chip, email and **Sign out** take about 25% of the first screen, and the title wraps. The owner asked for theme and units to move into a profile dropdown. This slice also meets PRD-0011's first two checkable outcomes (a header at most 64 px tall; theme and units in two taps).

- Governing PRD: [`PRD-0005: Now and Next Dashboard`](../../product/accepted/prd-0005-now-and-next-dashboard.md)
- Related: [`PRD-0011`](../../product/shaped/prd-0011-weather-ui-identity-layout-and-motion.md) (shaped)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/` in day and night, phone and desktop), with recorded fixtures only (ADR-0003, ADR-0020).
2. Reduced motion is tested: with `prefers-reduced-motion: reduce`, nothing non-essential animates.
3. Touched source files stay strictly under 500 lines, and stylesheets under 300 (ADR-0002).
4. No new dependencies (ADR-0016). Docs updated (`web-frontend.md`, the how-to).

## Acceptance Criteria

```gherkin
Scenario: Preferences live in the profile menu
  Given the owner's dashboard on a phone
  When they open the profile menu and choose Metric and Night
  Then temperatures read in °C, the night theme applies, and the header shows no unit or theme controls
```

```gherkin
Scenario: The menu is keyboard and screen-reader friendly
  Given the profile button has focus
  When the owner presses Enter, tabs through the controls and presses Escape
  Then the menu opens, every control is reachable, it closes and focus returns to the button
```

```gherkin
Scenario: The header is compact
  Given a 412×915 viewport
  When the dashboard renders
  Then the header is at most 64 px tall in day and night
```

## Mutation Testing Scope
- Web only. The menu's open and close state helper is covered by Vitest tables; behaviour is covered by Playwright with axe.

## Hypothesis Invariant Properties
- In Vitest, every route to closing (Escape, an outside click, focus leaving, a selection that navigates) returns focus to the trigger.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 260 lines.
- No new dependencies (ADR-0016). It uses the Popover API with an anchor-positioning fallback.
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- movie-ranking-v2's `TopNavBar.tsx` account pill and popover (with a Theme segmented control and exit presence) is the reference pattern, written fresh here.
- Platform support for anchor positioning and the sources are in [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md).
