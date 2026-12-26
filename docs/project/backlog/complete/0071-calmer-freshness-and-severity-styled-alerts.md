---
id: 'TASK-0071'
title: "Calmer freshness and severity-styled alerts"
status: Complete
prs: ["#67"]
created: 2026-12-25
target_bc: web
target_release: M9
slice_type: feat
persona: "Wren"
expected_lines: 220
dependencies:
  - SPIKE-0060
  - TASK-0062
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0011
governing_stories:
  - US-0071
mutation_scope: []
---

# TASK-0071: Calmer freshness and severity-styled alerts

## Summary
- **Freshness.** It moves to a small dot and relative time beside the station name ("Port Townsend · 3 h ago"). It turns amber only when stale, and gets an explanation in a tooltip and popover rather than a bold outlined chip.
- **Alerts.** They get severity styles from the `--signal-*` tokens: advisory (amber), watch (orange) and warning (red), each with an icon, an "until 6 PM tomorrow" countdown and a stack when there are several. The banner names the most severe alert and says "+2 more".
- **Live updates.** Opening a new alert since the last visit gets one `--motion-settle` attention pulse, and none under reduced motion.

**Design decisions (refined 2026-12-25):**
- **Freshness.** A 0.5 rem dot plus "Port Townsend · 3 h ago" in secondary text. `aging` turns the dot amber, and `stale` adds the amber word "stale". A `<button>` opens a small popover explaining the station choice and when the next run is due. The `freshness.ts` states are unchanged.
- **Severity.** It comes from the alert's NWS `severity` and event name: Warning (`--signal-warning`), Watch (`--signal-watch`) and Advisory or Statement (`--signal-advisory`). The order is warning, then watch, then advisory, then by onset.
- **Banner.** It shows the first alert with an icon, a title and "until 6 PM tomorrow" (from `ends`, else `expires`), plus "+N more" opening the dialog list.
- **New-alert pulse.** It is keyed by alert id in `localStorage` (`lw-seen-alerts`) and runs once.

**Touches:** `FreshnessChip.tsx`, `Hero.tsx`, `AlertBanner.tsx`, `AlertDialog.tsx`, `lib/freshness.ts`, `styles/hero.css` and `styles/shell.css` (or a new `styles/alerts.css`), tests `Hero.test.tsx`, `AlertBanner` tests and `e2e/alerts.spec.ts`.

## Problem Statement & Context
From [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md): the header takes about 25% of a phone's first screen, the page is about 4,580 px of equal-weight cards, nothing gives the answer in words, and the look has no identity tied to the place.

- Governing PRD: [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)
- Governing story: [`US-0071`](../../user_stories/accepted/us-0071-calmer-freshness-and-severity-styled-alerts.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/` in day and night, phone and desktop), with recorded fixtures only (ADR-0003, ADR-0020).
2. Reduced motion is tested: with `prefers-reduced-motion: reduce`, nothing non-essential animates.
3. Touched source files stay strictly under 500 lines, and stylesheets under 300 (ADR-0002).
4. No new dependencies (ADR-0016). Docs updated (`web-frontend.md`, the how-to).

## Acceptance Criteria

```gherkin
Scenario: Several alerts stack by severity
  Given a Gale Warning and a Coastal Flood Advisory
  When the banner renders
  Then the warning is shown first in the warning style with "+1 more"
```

## Mutation Testing Scope
- Web only. The pure helpers named in Touches are covered by exhaustive Vitest boundary tables (as for `units` and `freshness`, TASK-0017).

## Hypothesis Invariant Properties
- The pure helpers are total over their inputs (Vitest tables), and reduced motion yields no running animations.

## Scope & Architectural Invariants
- Target Bounded Context: `web`.
- Estimated Implementation Diff: about 220 lines.
- No new dependencies, web fonts or animation libraries (ADR-0016).
- File Length Limit: source files strictly <500 lines, and stylesheets under 300 (ADR-0002).

## Research Notes
- Sources and platform support: [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md). This was candidate slice C10.

## Completion Evidence (2026-12-26)

Shipped in #67 (commit `feat(web): calm the freshness chip and style alerts by severity`). The deploy succeeded at 2742cc4, and unsigned requests still answer `302` for `/` and `/sw.js` and `401` for `/data/now.json`.

- **Freshness.** It reads "Port Townsend · 12 min ago" beside a 0.5rem dot. The dot is green while fresh and amber once aging, and stale adds the word "stale". A "?" button explains the station and when the next update is due, and Escape returns focus to it.
- **Severity.** `lib/alerts.ts` assigns warning (`--signal-warning`, triangle), watch (`--signal-watch`, diamond) or advisory (`--signal-advisory`, circle), from the event name and then the NWS severity. It ranks warning, then watch, then advisory, each by onset. The signal tones are tested at 3:1 on every surface.
- **Banner.** It shows "until 6 PM tomorrow" (from `ends`, else `expires`) and "+N more". An unseen alert (`lw-seen-alerts`) pulses once, never under reduced motion.
- **Scenario.** A Gale Warning stacks above a Coastal Flood Advisory in the warning style with "+1 more". This is covered by Vitest and by `e2e/alerts.spec.ts`, which also checks that the pulse is gone after a reload, that no pulse animates under reduced motion, and axe in night with the explanation open.

Deviation: the explanation is a toggled panel rather than a native popover, because a top-layer popover cannot sit under its button without anchor positioning.
