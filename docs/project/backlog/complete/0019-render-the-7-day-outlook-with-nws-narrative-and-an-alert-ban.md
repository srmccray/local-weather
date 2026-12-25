---
id: 'TASK-0019'
title: "Render the 7-day outlook with NWS narrative and an alert banner"
status: Complete
prs: ["#45"]
created: 2026-12-24
target_bc: web
target_release: M4
slice_type: feat
persona: "Wren"
expected_lines: 430
dependencies:
  - TASK-0012
  - TASK-0013
  - TASK-0017
governing_adrs:
  - ADR-0016
  - ADR-0006
governing_prds:
  - PRD-0005
governing_stories:
  - US-0019
mutation_scope:
  - src/forecasts/periods.py
---

# TASK-0019: Render the 7-day outlook with NWS narrative and an alert banner

## Summary
A 7-day outlook with NWS's own words, and an alert banner above the hero.

**Backend:** the narrative comes from NWS's 12-hour `/forecast` periods, which nothing stores yet.
- `nws-forecast` also fetches `NwsAdapter.daily_forecast()` (14 periods) in the same run.
- `forecast_periods` (migration `0008`) is replaced on each fetch, because only the latest narrative is shown. Its columns: `number`, `name`, `start`, `end`, `is_daytime`, `temperature_c`, `precip_probability_pct`, `wind_speed_ms`, `wind_dir_deg`, `short_forecast`, `detailed_forecast` and `issued_at`.
- `src/forecasts/periods.py` (pure): `outlook(days, periods, zone)` pairs each `daily.json` day with its day and night periods, and `icon(short_forecast, is_daytime)` maps the wording to one of 9 icon keys (clear, partly, cloudy, rain, showers, snow, fog, wind, thunder).
- `daily.json` gains `periods` and, per day, `day` and `night` (`name`, `short`, `detailed`, `icon`, `pop`).

**Web**
- `Outlook.tsx`: day rows with the icon (`web/src/icons/`, own SVGs; NWS icon URLs are external and are not loaded), the precipitation chance, and high/low range bars on one shared week scale. The scale runs from the week's lowest low to its highest high, so the bars read together.
- Each row is a `<details>` that expands to the day and night narrative.
- A link to the NWS Seattle Area Forecast Discussion: `https://forecast.weather.gov/product.php?site=SEW&issuedby=SEW&product=AFD`.
- `AlertBanner.tsx` sits above the hero, from `alerts.json`:
  - It shows the first alert in banner order (TASK-0013), styled by significance (warning, watch or advisory), with "+2 more" when there are others.
  - Activating it opens a `<dialog>` with every active alert's headline, description and instructions.
  - It is a polite live region, so new alerts are announced.

**Docs:** `collector.md` (`daily.json` fields), `observation-store.md` (`forecast_periods`).

## Problem Statement & Context
The range-bar week view (shared min/max across days) reads faster than separate numbers. Model spread from Open-Meteo vintages can shade uncertainty later.

- Governing PRD: [`PRD-0005: Now and Next Dashboard`](../../product/accepted/prd-0005-now-and-next-dashboard.md)
- Governing story: [`US-0019`](../../user_stories/accepted/us-0019-render-the-7-day-outlook-with-nws-narrative-and-an.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Alert banner leads the page
  Given an active Coastal Flood Advisory
  When the dashboard renders
  Then a banner with the advisory headline appears above the hero and opens the full text
```

```gherkin
Scenario: Week range bars share one scale
  Given a week with lows from 34 to 41 and highs from 44 to 52
  When the outlook renders
  Then every bar is positioned on the same 34-52 degF scale
```

```gherkin
Scenario: The NWS narrative is collected and published
  Given the recorded 12-hour forecast with 14 periods
  When a collector run writes rows
  Then daily.json pairs each day with its day and night narrative and an icon
```

## Mutation Testing Scope
- Target module: `src/forecasts/periods.py`, at >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Every period is attached to at most one day, on the local date its start falls on, and day periods attach as `day` and night periods as `night`.
- `icon` returns one of the 9 keys for any text.

## Scope & Architectural Invariants
- Target bounded context: `forecasts` (store and pairing) plus `web`.
- estimated_lines: 430.
- Touched source files stay strictly under 500 lines (ADR-0002).


- **NWS `/forecast`** (the recorded fixture, 2026-12-24) has 14 periods, starting with "This Afternoon". Each has a `temperature` in °F, `probabilityOfPrecipitation.value`, `shortForecast` ("Slight Chance Light Rain") and `detailedForecast`. `NwsAdapter.daily_forecast()` already normalizes them to `ForecastPeriod`.

## Completion Evidence (2026-12-25)

Migration `0008` ran on deploy: prod `alembic_version` is `0008`, and `forecast_periods` holds 14 rows. Prod `daily.json` pairs Christmas Day (`partly`) with Tonight (`rain`), Saturday with Saturday Night, and so on, and lists 14 `periods`. Deviations: the keys are `day_period` and `night_period` (`day` is the date key); `icon()` takes only the wording, with night glyphs drawn by the client; a failed `/forecast` fetch keeps the vintage and makes the run `partial`. Mutation: `forecasts.periods` 94%. Deployed from #45 on 2026-12-25 (the deploy job succeeded; the bundle in the site bucket contains the hero, chart, sky card, outlook and alert dialog). CI passed Vitest and Playwright with axe on Pixel 7 and desktop, light and dark.
