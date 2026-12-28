---
id: SPIKE-0094
title: 'SPIKE: Review the dashboard against peer apps'
status: Graduated
prs: ["#89"]
dependencies: []
governing_adrs:
- ADR-0027
- ADR-0003
governing_prds:
- PRD-0015
governing_stories: []
target_bc: web
target_release: M14
hypothesis: A measured review of the built dashboard (heuristics, the WCAG 2.2 AA checks axe cannot make, and steps-to-answer on four everyday tasks) finds at least five fixable problems worth more than any redesign.
timebox: 1d
persona: Quinn
slice_type: spike
---

# SPIKE-0094: Review the dashboard against peer apps

## Hypothesis
A measured review of the built dashboard finds at least five fixable problems worth more than any redesign. It uses Nielsen's heuristics, the WCAG 2.2 AA checks axe cannot make, and steps-to-answer on four everyday tasks.

## Method (timebox 1 day, 2026-12-28)
1. **Measure.** A throwaway Playwright spec (not committed) on the e2e fixtures, so no real data appears. It ran at 412 × 915 and 1280 × 800, by day and by night, and recorded:
   - the page height
   - what sits on the first screen
   - the headings
   - every interactive element under 24 × 24 px
   - each Tab stop and whether the sticky header hides it
   - the rendered height of every SVG label
   - overflow at 320 px wide, at 200 % text, and with WCAG 1.4.12 text spacing
2. **Read the screenshots** for the heuristics.
3. **Walk the four PRD tasks** on this site, counting taps and screens.
4. **Peers.** Leave a table for the owner's phone timings. The four phone-only apps cannot be timed honestly from here.

## Findings
The detail and the numbers are in [the review](../../../explanation/ux-review-2027.md).

- **F1, high: chart labels are 4.6–5 px tall.** The tide and 48-hour charts draw 10-unit text in a 720-unit `viewBox` that a 330 px card scales down.
- **F2, high: targets under 24 px (SC 2.5.8).** The heatmap's 365 adjacent 14 px cells, and the 21 px Good day for… buttons.
- **F3, medium: "Is tonight a king tide?"** Answered only by a 5 px chart label or the list below the chart.
- **F4, medium: the alert banner says the event twice,** in its title and again in the NWS headline.
- **F5, medium: "What were the last 30 days like?"** About 6 screens down on a phone, with no summary, only 30 cells of a 365-cell heatmap.
- **F6, low: the phone hero's wind compass** has a row to itself.
- **Passed:**
  - Focus never hides under the sticky header (39 Tab stops in each run).
  - axe passes by day and by night.
  - The jacket and rain-soon questions are answered on the first screen with no taps.
- **Checked and dismissed:**
  - Reflow at 320 px and 200 %: the radar crops its tile map, and the heatmap scrolls in its own region, which SC 1.4.10 allows for two-dimensional content.
  - The text-spacing hits were `visually-hidden` captions.
  - A nested H2 sits inside a closed `<dialog>`, so it is not in the accessibility tree.

## Decision
Graduated into TASK-0095 to TASK-0099 (Group U). No ADR: each fix applies existing rules.

| Finding | Task |
|---|---|
| F1 chart labels | TASK-0095 |
| F2 target size | TASK-0096 |
| F3 king tide in words | TASK-0097 |
| F4 alert banner | TASK-0098 |
| F5 last 30 days | TASK-0099 |
| F6 wind compass | not filed yet (PRD-0015) |

## Sources
- Nielsen Norman Group, "10 Usability Heuristics for User Interface Design".
- W3C, WCAG 2.2: SC 1.4.10 Reflow, 1.4.12 Text Spacing, 2.4.11 Focus Not Obscured (Minimum) and 2.5.8 Target Size (Minimum).
