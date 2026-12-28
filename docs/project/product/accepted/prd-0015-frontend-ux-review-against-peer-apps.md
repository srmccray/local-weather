---
id: '0015'
title: Front-End UX Review Against Peer Apps
status: Accepted
created: 2026-12-27
target_persona: Quinn
component: web
---

# PRD-0015 — Front-End UX Review Against Peer Apps

## Who this is for

- **Quinn**: needs an honest review of the dashboard as built, now that PRD-0011 has shipped, measured against the weather and tide apps people actually use.
- **Wren**: wants the everyday questions answered faster.

## What the person cannot do today

- SPIKE-0060 researched patterns before the redesign. Nothing has since checked the built result: the sections, meteogram, sheets, alerts and motion, on real phone and desktop sizes.
- There is no record of where the site is better or worse than peer apps on the tasks that matter.

## What good looks like

1. **A complete review.** It covers every card, menu and sheet on phone and desktop in both themes, by Nielsen's heuristics, the WCAG 2.2 AA spot checks automated tests cannot reach, and information density.
2. **Benchmarked against peer apps.** Task-based comparisons with Apple Weather, Carrot Weather, meteoblue, Windy, Weather Underground, Flowx, NWS forecast pages and a tide app (Tides Near Me or similar). The tasks are:
   - Should I take a jacket?
   - When does the rain start?
   - Is tonight a king tide?
   - What were the last 30 days like?
3. **A ranked list of improvements**, each filed as a candidate slice with evidence (screenshots without data, measurements), into a new or existing PRD.

## What this does not do

- A redesign in itself. The review produces the backlog, and the work follows.
- Copying any app's look. The Tideline identity (ADR-0027) stands.

## Checkable Outcomes

1. Each of the eight peer apps is compared on the same task list, with time-to-answer and steps recorded for this site and for each peer.
2. Every finding cites a heuristic, a measurement or a peer comparison, and has a severity.
3. At least the top five findings become refined tasks with blackbox acceptance criteria.

## Linked User Stories

- [`US-0095`: Keep chart labels legible at every width](../../user_stories/accepted/us-0095-keep-chart-labels-legible-at-every-width.md)
- [`US-0096`: Meet the 24 px target size](../../user_stories/accepted/us-0096-meet-the-24-px-target-size.md)
- [`US-0097`: Say king tide tonight in the tide summary](../../user_stories/accepted/us-0097-say-king-tide-tonight-in-the-tide-summary.md)
- [`US-0098`: Shorten the alert banner](../../user_stories/accepted/us-0098-shorten-the-alert-banner.md)
- [`US-0099`: Summarise the last 30 days](../../user_stories/accepted/us-0099-summarise-the-last-30-days.md)

## Candidate Slices (filed on acceptance, 2026-12-28)

SPIKE-0094 ran the site-side review and graduated its top five findings into TASK-0095 to TASK-0099 (Group U). See [the review](../../../explanation/ux-review-2027.md).

- **Outcome 1 is partly open.** Four of the eight peers (Apple Weather, Carrot Weather, Flowx and a tide app) are phone apps, and time-to-answer needs a person with a phone. The review records steps-to-answer for this site; the owner fills in the peer timings in the review's table, and any new finding becomes a candidate slice.
- **Not filed yet:** the phone hero's wind compass sits alone on its own row (about 90 px of the first screen).

### As proposed

- **SPIKE: full UI/UX review against peer weather and tide apps** (spike): run the heuristic review, the task benchmark and an accessibility walk-through on phone and desktop. Write `docs/explanation/ux-review-2027.md` and file the ranked findings as candidate slices.
- **Fix the top findings** (task group): refined from the spike's ranked list when this PRD is accepted.
