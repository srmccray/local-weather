---
id: '0021'
title: Phone Polish
status: Idea
created: 2026-12-28
target_persona: Wren
component: web
---

# PRD-0021 — Phone Polish

## Who this is for

- **Wren**: mostly checks the site on a phone, and wants the first screen to carry more of the answer.

## What the person cannot do today

- **The wind compass has a row to itself.** On a 412 px phone the hero spends about 90 px of the first screen on it (UX review F6, `docs/explanation/ux-review-2027.md`).
- **The first screen holds only the hero.** The 48-hour headline ("Rain likely after 5 PM") sits below the fold, though it answers "when does the rain start?" beyond two hours.
- **Small phone rough edges** found in passing: the stale-observation chip and its "?" on their own line, and the outlook's 70 % chance column on narrow screens.

## What good looks like

1. **A denser first screen.** The wind sits beside the conditions on phones, and the hero's details tighten so the 48-hour headline reaches the first screen at 412 × 915.
2. **A phone pass.** Each card at 360 and 412 px is checked for wasted rows, orphaned chips and awkward wrapping, and each finding is fixed or filed.
3. **Nothing lost.** Every value on the hero today is still there.

## What this does not do

- Change the desktop layout.
- Remove information to save space.

## Checkable Outcomes

1. At 412 × 915 the 48-hour headline is fully inside the first screen, and the compass shares a row with the condition text.
2. At 360 and 412 px no hero value wraps onto a line of its own, and CLS and LCP stay within the lab budget (TASK-0073).
3. axe passes in both themes, and every hero value present before is still present (a Playwright inventory).

## Linked User Stories

- None yet; stories are written when this PRD is accepted.

## Candidate Slices (filed into the backlog when this PRD is accepted)

- **Put the wind beside the conditions on phones** (task).
- **Tighten the phone hero so the 48-hour headline is on the first screen** (task).
- **Phone pass over every card at 360 and 412 px** (spike, then tasks).
