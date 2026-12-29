---
id: '0019'
title: Best-Model Forecast
status: Accepted
created: 2026-12-28
target_persona: Wren
component: forecasts
---

# PRD-0019 — Best-Model Forecast

## Who this is for

- **Wren**: wants the forecast the site shows to be the one that has actually been right at this house.

## What the person cannot do today

- "Who forecasts my house best?" (TASK-0059) scores each source against our own observations: skill, bias and rain chance at 24 h. The hero, the 48 hours and the outlook still use a fixed source, so the scores inform but change nothing.

## What good looks like

1. **Per variable, the best recent source.** For temperature, wind, rain chance and rain amount, use the source with the best rolling skill over the last 30 days at the 24 h lead. Fall back to the fixed source until a source has enough paired days.
2. **Optional bias correction.** Subtract a source's rolling mean bias for temperature when it is steady.
3. **Said in the UI.** The 48-hour headline and the verification card say which source each variable comes from and why ("Temperature from HRRR, best over 30 days").
4. **Reversible.** A setting falls back to the fixed source.

## What this does not do

- Train a model. This is selection and a bias shift from scores we already compute.
- Change the nowcast (PRD-0013), which has its own two-model rule.

## Checkable Outcomes

1. With fixture scores where source B beats A on temperature, the 48 hours draws B's temperatures, and A's for a variable where A wins.
2. With fewer than 14 paired days, the fixed source is used, and the card says so.
3. A property test: the blended series always equals one source's values (or that value minus the stated bias), never an unexplained mix.

## Linked User Stories

- [`US-0117`](../../user_stories/accepted/us-0117-trust-the-rain-scores.md): Trust the rain scores
- [`US-0118`](../../user_stories/accepted/us-0118-let-the-best-source-win.md): Let the best source win
- [`US-0119`](../../user_stories/accepted/us-0119-see-the-chosen-forecast.md): See the chosen forecast
- [`US-0120`](../../user_stories/accepted/us-0120-know-where-the-forecast-comes-from.md): Know where the forecast comes from

## Refinement notes (SPIKE-0116, 2026-12-28)

- **Fewer variables.** Only temperature and rain chance are scored, so only they can be chosen. Wind and rain amount stay on NWS.
- **A 90-day window.** The scores use the stored 90-day window, not 30 days, with hysteresis (ADR-0035).
- **Rain chance waits on dry hours.** It becomes selectable once rain verification counts dry hours.

## Slices (filed 2026-12-28 as Group Y, Milestone 18)

- **[SPIKE-0116](../../backlog/complete/0116-spike-choose-a-forecast-source-per-variable-from-the-scores.md): per-variable selection and bias correction from the verification scores** (spike, graduated into ADR-0035).
- **[TASK-0117](../../backlog/complete/0117-count-dry-hours-in-rain-verification.md): count dry hours in rain verification** (fix).
- **[TASK-0118](../../backlog/complete/0118-select-the-best-source-each-night.md): select the best source each night** (task): a pure domain selector, mutation-tested.
- **[TASK-0119](../../backlog/complete/0119-publish-the-blended-forecast.md): publish the blended forecast read model** (task).
- **[TASK-0120](../../backlog/complete/0120-say-which-source-each-variable-uses.md): say which source each variable uses** (task): the 48-hour headline, the verification card and the Forecast setting.
