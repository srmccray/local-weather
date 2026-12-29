# ADR-0037: Phone First Screen

## Status
Accepted

## Date
2026-12-29

## Context
On a 412 × 915 phone the hero is 671 px tall, and the 48-hour headline starts at 940 px, below the fold. [SPIKE-0126](../../backlog/complete/0126-spike-measure-the-phone-first-screen-and-pass-every-card.md) found three causes:
- the wind compass on a row of its own (UX review F6)
- a facts grid with a lone third row and a wrapped chip
- a freshness line that splits

It also found three small defects in other cards (PRD-0021).

## Decision
1. **Phones only.** Every rule here applies below the dashboard's 56rem container breakpoint. The desktop layout does not change (PRD-0021, "What this does not do").
   - **Floor (TASK-0127).** The side-by-side hero applies only from a 20rem section, a 360 px phone. A 320 px phone, or 200 % text, keeps the stacked layout, because the temperature and conditions do not fit side by side there (the WCAG 1.4.10 reflow test).
2. **Wind beside the conditions.**
   - The compass moves into the condition column, under "Feels like", at 3.5rem, with its speed and gust text beside it rather than below.
   - Its accessible name and values are unchanged.
3. **Facts in three columns.**
   - The hero facts use three equal columns with `--space-2` gaps, so five facts take two rows.
   - The normal chip follows the high and low inline, and a value and its chip wrap as one unit.
4. **The freshness line stays whole.** The age ("3 h 5 min ago") does not break inside, and the status chip and its "?" button wrap together.
5. **Nothing is dropped.** Every value, label and control the hero shows today stays. The layout is the only thing that changes.
6. **Budgets, checked in Playwright:**
   - At 412 × 915 with one alert banner, the 48-hour headline's box ends inside the first screen.
   - At 360 and 412 px no hero value is the only thing on its line.
   - CLS and LCP stay within the lab budget (TASK-0073).
7. **Card fixes from the phone pass.**
   - The tide list's "King tide" badge is inline with its high.
   - The history day picker keeps the date field and "Open" on one row.
   - The Next 48 hours axis labels sit clear of the plot. Its margins are kept in CSS px (`plotEdges`, 32 px left and 40 px right), so they grow as the chart narrows (TASK-0129).

## Consequences
- **Gains.** The first phone screen answers "now" and "the next 48 hours" together.
- **Costs.** The compass is smaller on phones, but it keeps its arrow and cardinal letters.
- **Guarding it.** A Playwright inventory and box checks guard the layout, so a future card or value that pushes the headline out fails a test rather than going unnoticed.
