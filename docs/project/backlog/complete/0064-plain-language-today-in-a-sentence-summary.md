---
id: 'TASK-0064'
title: "Plain-language \"today in a sentence\" summary"
status: Complete
prs: ["#63"]
created: 2026-12-25
target_bc: forecasts
target_release: M9
slice_type: feat
persona: "Wren"
expected_lines: 300
dependencies:
  - SPIKE-0060
governing_adrs:
  - ADR-0016
  - ADR-0006
  - ADR-0009
  - ADR-0014
governing_prds:
  - PRD-0011
governing_stories:
  - US-0064
mutation_scope:
  - src/forecasts/summary.py
---

# TASK-0064: Plain-language "today in a sentence" summary

## Summary
A generated headline under the hero temperature, such as "Rain from about 11 PM, heaviest after 2 AM. Gusts to 30 mph tomorrow morning. King tide at 7:48 PM."
- **Domain** (`forecasts/summary.py`, pure): `summarise(hours, alerts, tides, now, zone)` picks at most three clauses by priority:
  - an active warning
  - precipitation onset, end or peak in the next 24 h (≥ 40% PoP or ≥ 0.25 mm/h)
  - wind gusts ≥ 25 mph
  - a temperature swing of ≥ 15 °F, or a freeze
  - a king tide or coastal flood
  - otherwise "Dry and calm through tomorrow."
- Times are rounded to the hour ("about 11 PM"). Each clause comes from a template with unit-neutral numbers, which the web formats in the owner's units.
- **Read model.** `now.json` gains `summary: {clauses: [{kind, at, value}], generated_from}`. The web renders it from a phrase table, so units and the 12/24-hour setting apply.
- **Tests.** BDD from recorded hourly fixtures, plus Hypothesis properties: never more than three clauses, a warning always first, and no clause in the past.

**Design decisions (refined 2026-12-25):**
- **Clauses.** `Clause(kind, at, value)`, with `kind` one of `warning`, `rain_start`, `rain_end`, `rain_peak`, `gust`, `freeze`, `swing`, `king_tide`, `coastal_flood` or `dry`.
- **Priority.** warning > coastal_flood > rain_start/rain_end > gust > freeze > swing > king_tide, keeping at most three.
- **Thresholds.** Rain onset is the first hour with PoP ≥ 40% or `precip_mm` ≥ 0.25. Rain end is the first dry hour after that. The peak is the wettest hour if it is ≥ 2 mm/h. A gust counts at ≥ 11.2 m/s (25 mph). A freeze is any hour ≤ 0 °C. A swing is max − min ≥ 8.3 °C. All are over the next 24 h.
- **Times.** `at` is UTC, and the web rounds it to the local hour ("about 11 PM"; "tomorrow morning" for 06:00 to 11:59 the next day).
- **Context.** `forecasts` cannot import `almanac` (ADR-0014), so `ingestion` passes tides as `(time, height_m, is_king)` tuples and alerts as `(event, severity, ends)`.
- **Web.** `phrase.ts` maps clauses to text with the owner's units: "Rain from about 11 PM", "Gusts to 30 mph tomorrow morning", "King tide 7:48 PM". The text sits under the hero temperature in a `<p>` with no live region; it is static per load.

**Touches:** new `src/forecasts/summary.py` (pure; depends on `core` only), `src/ingestion/read_models.py` (`now.json` gains `summary`), `src/ingestion/publish.py` (passes tide extremes as plain values), new `web/src/summary/phrase.ts` and `Summary.tsx`, `Hero.tsx`, `api/readModels.ts`, tests `tests/features/summary.feature`, `tests/test_summary_bdd.py`, `tests/test_summary_properties.py`, `summary/phrase.test.ts`.

## Problem Statement & Context
From [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md): the header takes about 25% of a phone's first screen, the page is about 4,580 px of equal-weight cards, nothing gives the answer in words, and the look has no identity tied to the place.

- Governing PRD: [`PRD-0011: Weather UI Identity, Layout and Motion`](../../product/accepted/prd-0011-weather-ui-identity-layout-and-motion.md)
- Governing story: [`US-0064`](../../user_stories/accepted/us-0064-plain-language-today-in-a-sentence-summary.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/` in day and night, phone and desktop), with recorded fixtures only (ADR-0003, ADR-0020).
2. Reduced motion is tested: with `prefers-reduced-motion: reduce`, nothing non-essential animates.
3. Touched source files stay strictly under 500 lines, and stylesheets under 300 (ADR-0002).
4. No new dependencies (ADR-0016). Docs updated (`web-frontend.md`, the how-to).

## Acceptance Criteria

```gherkin
Scenario: Rain onset leads the sentence
  Given hourly fixtures with rain starting at 23:00 and gusts to 30 mph at 08:00
  When the read models publish
  Then the summary reads rain from about 11 PM, then gusts to 30 mph tomorrow morning
```

```gherkin
Scenario: A warning always comes first
  Given an active Gale Warning and rain this evening
  When the read models publish
  Then the first clause is the warning
```

## Mutation Testing Scope
- Target module: `src/forecasts/summary.py`, at >=80% under Mutmut (ADR-0009). Tests use a non-Pacific zone.

## Hypothesis Invariant Properties
- At most three clauses; an active warning is always first; no clause refers to a past hour; adding a dry hour never adds a rain clause.

## Scope & Architectural Invariants
- Target Bounded Context: `forecasts` and `web`.
- Estimated Implementation Diff: about 300 lines.
- No new dependencies, web fonts or animation libraries (ADR-0016).
- File Length Limit: source files strictly <500 lines, and stylesheets under 300 (ADR-0002).

## Research Notes
- Sources and platform support: [`SPIKE-0060`](../complete/0060-spike-research-modern-weather-app-ui-ux-and-motion.md). This was candidate slice C3.
- mutation: `src/forecasts/summary.py` >=80% (ADR-0009).

## Completion Evidence (2026-12-26)

Shipped in #63 (commit `feat: say today in a sentence under the hero temperature`).

- **Summary model.** `forecasts/summary.py` picks at most three clauses for the next 24 hours, by priority: warnings, coastal flooding, rain starting or ending, peak rain, gusts, freezing, a temperature swing, and king tides. `now.json` carries them as `summary`.
- **Phrasing.** The web phrases the clauses in the reader's units and time zone (`summary/phrase.ts`).
- **Tests.**
  - BDD scenarios: `tests/features/summary.feature`.
  - Property tests: `tests/test_summary_properties.py` (one to three clauses, none in the past).
  - mutmut: 91% killed, and the survivors are equivalent.
- **Prod.** After the deploy, the 02:33 UTC collect published `summary` in prod `now.json`. It held three clauses: a Coastal Flood Warning until 10 AM, rain starting at 4 AM, and gusts of about 35 mph at 11 AM.

Documented in `docs/reference/collector.md`.
