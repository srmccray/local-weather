---
id: '0011'
title: Weather UI Identity, Layout and Motion
status: Accepted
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

- [`US-0061`: Move theme, units and service status into a profile dropdown](../../user_stories/accepted/us-0061-move-theme-units-and-service-status-into-a-profile.md)
- [`US-0062`: Tideline identity tokens, type scale and motion tokens](../../user_stories/accepted/us-0062-tideline-identity-tokens-type-scale-and-motion-tok.md)
- [`US-0063`: Living-sky hero background from sun altitude and conditions](../../user_stories/accepted/us-0063-living-sky-hero-background-from-sun-altitude-and-c.md)
- [`US-0064`: Plain-language "today in a sentence" summary](../../user_stories/accepted/us-0064-plain-language-today-in-a-sentence-summary.md)
- [`US-0065`: Sections, sticky section nav and a two-column desktop grid](../../user_stories/accepted/us-0065-sections-sticky-section-nav-and-a-two-column-deskt.md)
- [`US-0066`: Meteogram upgrade for the next 48 hours, with scrubbing](../../user_stories/accepted/us-0066-meteogram-upgrade-for-the-next-48-hours-with-scrub.md)
- [`US-0067`: A hand-drawn SVG condition icon set with day and night variants](../../user_stories/accepted/us-0067-a-hand-drawn-svg-condition-icon-set-with-day-and-n.md)
- [`US-0068`: Apply the motion system: reveals, chart draw-on, number tweens and view transitions](../../user_stories/accepted/us-0068-apply-the-motion-system-reveals-chart-draw-on-numb.md)
- [`US-0069`: Sun-arc and moon-phase visual for the sky card](../../user_stories/accepted/us-0069-sun-arc-and-moon-phase-visual-for-the-sky-card.md)
- [`US-0070`: Day detail sheet from the 7-day outlook](../../user_stories/accepted/us-0070-day-detail-sheet-from-the-7-day-outlook.md)
- [`US-0071`: Calmer freshness and severity-styled alerts](../../user_stories/accepted/us-0071-calmer-freshness-and-severity-styled-alerts.md)
- [`US-0072`: Accessibility pass: forced colours, 200% zoom and chart data tables](../../user_stories/accepted/us-0072-accessibility-pass-forced-colours-200-zoom-and-cha.md)
- [`US-0073`: Front-end performance budget in CI](../../user_stories/accepted/us-0073-front-end-performance-budget-in-ci.md)

## Candidate Slices (filed 2026-12-25)

- C1 is TASK-0062: Tideline identity tokens, type scale and motion tokens
- C2 is TASK-0063: Living-sky hero background from sun altitude and conditions
- C3 is TASK-0064: Plain-language "today in a sentence" summary
- C4 is TASK-0065: Sections, sticky section nav and a two-column desktop grid
- C5 is TASK-0066: Meteogram upgrade for the next 48 hours, with scrubbing
- C6 is TASK-0067: A hand-drawn SVG condition icon set with day and night variants
- C7 is TASK-0068: Apply the motion system: reveals, chart draw-on, number tweens and view transitions
- C8 is TASK-0069: Sun-arc and moon-phase visual for the sky card
- C9 is TASK-0070: Day detail sheet from the 7-day outlook
- C10 is TASK-0071: Calmer freshness and severity-styled alerts
- C11 is TASK-0072: Accessibility pass: forced colours, 200% zoom and chart data tables
- C12 is TASK-0073: Front-end performance budget in CI
- The profile dropdown is TASK-0061.
