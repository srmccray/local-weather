---
id: '0019'
title: Best-Model Forecast
status: Idea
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

- None yet; stories are written when this PRD is accepted.

## Candidate Slices (filed into the backlog when this PRD is accepted)

- **SPIKE: per-variable selection and bias correction from the verification scores** (spike): the minimum paired days, the lead time, hysteresis so the source does not flip daily, and an ADR.
- **Publish a blended forecast read model** (task): a pure domain selector, mutation-tested.
- **Say which source each variable uses** (task): the 48-hour headline and the verification card.
