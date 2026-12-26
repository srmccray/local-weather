---
id: 'TASK-0061'
title: "Move theme, units and service status into a profile dropdown"
status: Complete
prs: ["#61"]
created: 2026-12-25
target_bc: web
target_release: M9
slice_type: feat
persona: "Wren"
expected_lines: 260
dependencies:
  - SPIKE-0060
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0011
governing_stories:
  - US-0061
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

**Design decisions (refined 2026-12-25):**
- **Platform.** The panel is `popover="auto"`, which gives Escape and outside-click light dismiss natively. The trigger calls `showPopover()` and `hidePopover()` and listens for `toggle` to keep React state in sync. Where `showPopover` is missing (jsdom, older browsers), a `data-open` attribute and document listeners give the same behaviour.
- **Placement.** CSS anchor positioning (`anchor-name` on the trigger, `position-anchor` plus `top: anchor(bottom)` on the panel), under `@supports`; otherwise `position: fixed` under the header's right edge. On viewports under 600 px it is a full-width sheet below the header.
- **Focus.** Opening moves focus to the first control. Closing by Escape, an outside click or a selection that navigates (Sign out) returns focus to the trigger. Tab past the last control closes it.
- **Header.** The title is `Greenbank` (with `, WA` visually hidden on phones), plus the `Whidbey Island` subtitle, the avatar and nothing else. The status line moves into the menu, and its `aria-live` region keeps announcing changes.
- Removes `UnitToggle` and `ThemeToggle` from the header in every state, including the offline gate (TASK-0020).

**Touches:** `App.tsx` (header), new `profile/ProfileMenu.tsx` replacing `OwnerMenu.tsx`, `ThemeContext.tsx` and `UnitsContext.tsx` (the toggles become segmented controls used inside the menu), `StatusChip.tsx` (rendered as a menu row), new `lib/presence.ts` (`useExitPresence`), new `styles/profile.css`, `styles/shell.css`, `App.test.tsx`, `e2e/shell.spec.ts`, new `e2e/profile.spec.ts`.

## Problem Statement & Context
From [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md): the header takes about 25% of a phone's first screen, the page is about 4,580 px of equal-weight cards, nothing gives the answer in words, and the look has no identity tied to the place.

- Governing PRD: [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)
- Governing story: [`US-0061`](../../user_stories/accepted/us-0061-move-theme-units-and-service-status-into-a-profile.md)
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
- Web only. The pure helpers named in Touches are covered by exhaustive Vitest boundary tables (as for `units` and `freshness`, TASK-0017).

## Hypothesis Invariant Properties
- The pure helpers are total over their inputs (Vitest tables), and reduced motion yields no running animations.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 260 lines.
- No new dependencies, web fonts or animation libraries (ADR-0016).
- File Length Limit: source files strictly <500 lines, and stylesheets under 300 (ADR-0002).

## Research Notes
- Sources and platform support: [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md).

## Completion Evidence (2026-12-25)

Shipped in #61 (commit `feat(web): move theme, units and status into a profile menu`). The deploy succeeded at 14a59c5, and unsigned requests still answer `302` for `/` and `/sw.js` and `401` for `/data/now.json`.

Playwright (`e2e/profile.spec.ts`) covers the following:
- Metric and Night are chosen from the menu, and the header has no unit or theme controls.
- From the keyboard, Enter opens the menu, focus lands on `US`, and Tab reaches Metric, System, Day, Night and Sign out. axe passes, and Escape closes the menu and returns focus to the button.
- An outside click closes it.
- At 412 px wide the header is at most 64 px tall in day and night, with the temperature in view.

Vitest covers the jsdom fallback: Escape, an outside click and focus leaving close it, focus returns to the button, Sign out navigates, and an unhealthy service shows in the button's name.

Deviation: no `lib/presence.ts`. The menu's exit uses CSS `@starting-style` and `allow-discrete`, so the JS exit-presence hook moves to TASK-0068, which needs it for dialogs.
