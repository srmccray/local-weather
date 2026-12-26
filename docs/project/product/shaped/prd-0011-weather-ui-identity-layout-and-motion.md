---
id: '0011'
title: Weather UI Identity, Layout and Motion
status: Shaped
created: 2026-12-25
target_persona: Wren
component: web
---

# PRD-0011 — Weather UI Identity, Layout and Motion

## Who this is for

- **Wren**: glancing at a phone by the door, wanting the answer before scrolling.
- **Quinn**: keeping the dashboard coherent, accessible and recognisably its own as it grows.

## What the person cannot do today

- **The header gets in the way.** Preferences and status crowd the top of the phone screen (about 25% of the first screen).
- **The page is hard to navigate.** Eleven equal cards form a page about 4,580 px tall, with no way to jump between sections.
- **The answer isn't in words.** No plain-language summary pulls together what the chart, the outlook and the alerts say.
- **The look is generic.** It has no identity tied to the place, and almost no motion to make changes legible.

## What good looks like

1. Theme, units and service status live in a profile dropdown, and the header is a single compact row.
2. A sentence summarises the next day in plain language, above the fold.
3. Sections (Now, Coast, Sky, Climate) can be reached in one tap, and desktop uses the width.
4. The "Tideline" identity is visible: a place-based palette, a sky that follows the sun and conditions, and a hairline tide motif.
5. Motion explains changes, and it disappears completely under reduced motion.

## What this does not do

- Adopt movie-ranking-v2's look, or add any npm dependency, web font or animation library (ADR-0016).
- Use decoration that lowers contrast or hides data.
- Add new data sources.

## Checkable Outcomes

1. On a 412×915 viewport, the header is at most 64 px tall, and the hero temperature and the summary sentence are visible without scrolling, in both themes.
2. Theme and units are changed from the profile menu in two taps, and there are no theme or unit controls left in the header.
3. With `prefers-reduced-motion: reduce`, `document.getAnimations()` is empty 1 s after load, except for a radar loop the user has started.
4. axe reports 0 serious or critical issues in every state in day and night. The gzipped JS stays within 25 kB of the 2026-12-25 build.

## Linked User Stories

- None yet; stories are written when this PRD is accepted.

## Candidate Slices (filed into the backlog when this PRD is accepted)

Each slice is specified in full in [`SPIKE-0060`](../../backlog/complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md#candidate-slice-specifications-prd-0011). The profile dropdown is already Proposed as TASK-0061 under PRD-0005.

- **C1: Tideline identity tokens, type scale and motion tokens** (task)
- **C2: Living-sky hero background from sun altitude and conditions** (task)
- **C3: Plain-language "today in a sentence" summary** (task)
- **C4: Sections, sticky section nav and a two-column desktop grid** (task)
- **C5: Meteogram upgrade for the next 48 hours, with scrubbing** (task)
- **C6: A hand-drawn SVG condition icon set with day and night variants** (task)
- **C7: Apply the motion system: reveals, chart draw-on, number tweens and view transitions** (task)
- **C8: Sun-arc and moon-phase visual for the sky card** (task)
- **C9: Day detail sheet from the 7-day outlook** (task)
- **C10: Calmer freshness and severity-styled alerts** (task)
- **C11: Accessibility pass: forced colours, 200% zoom and chart data tables** (task)
- **C12: Front-end performance budget in CI** (task)
