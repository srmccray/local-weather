---
id: 'TASK-0017'
title: "Serve the Now read model and render the current-conditions hero"
status: Complete
prs: ["#45"]
created: 2026-12-24
target_bc: web
target_release: M4
slice_type: feat
persona: "Wren"
expected_lines: 420
dependencies:
  - TASK-0003
  - TASK-0031
governing_adrs:
  - ADR-0016
  - ADR-0022
  - ADR-0006
  - ADR-0018
  - ADR-0024
governing_prds:
  - PRD-0005
governing_stories:
  - US-0017
mutation_scope:
  - src/ingestion/now_summary.py
---

# TASK-0017: Serve the Now read model and render the current-conditions hero

## Summary
Replace the "Now" placeholder with the current-conditions hero.

It reads only the published read models: `now.json` for the latest per-station observations and `hourly.json` for the primary station's last 24 h. **No `GET /api/v1/now` is added.** Page views must never wake the database (ADR-0018), and `dev.py collect` already writes the same files locally, so a second, database-backed path would only drift.

**Read model additions** (`src/ingestion/now_summary.py`, pure, rendered into `now.json`):
- `station_names`: `K0S9` Port Townsend, `KNUW` Whidbey NAS, `KPAE` Paine Field, `C1035` CWOP C1035.
- `today`, for the primary station since local midnight in `HOME_TZ`:
  - `high_c` and `low_c`
  - `precip_mm`, the sum of `precip_last_hour_mm` (null when no hour reported it)
  - `pressure_tendency_hpa`: sea-level pressure now minus the reading nearest 3 h earlier, or null without one within ±30 min
  - `pressure_trend`: `rising`, `falling` or `steady`, with ±1 hPa as steady

**Web** (`web/src/`):
- `lib/units.ts`: °C to °F, m/s to mph, hPa to inHg, mm to in. The `US`/`Metric` preference defaults to US and is kept in `localStorage`.
- `lib/feelsLike.ts`: NWS wind chill at or below 50 °F with wind of at least 3 mph; NWS heat index (Rothfusz, with its adjustments) at or above 80 °F; otherwise the temperature.
- `lib/freshness.ts`: age text, plus a state of `fresh` (under 90 min), `aging` (under 3 h) or `stale`.
- `useReadModel(name)`: fetches through `fetchReadModel`, refreshes every 5 minutes and on `visibilitychange`, and keeps the last good document on errors.
- `Hero.tsx`:
  - the big temperature and feels-like
  - the condition (`description`)
  - `WindCompass.tsx`: an SVG arrow with speed and gust, labelled for screen readers
  - humidity and dew point
  - pressure with a trend arrow
  - today's high, low and precipitation
- `FreshnessChip.tsx`: `12 min ago · Port Townsend`, with the `aging`/`stale` styles. A stale chip announces `stale` through `aria-live`.
- `UnitToggle.tsx` in the header.
- **Loading and errors:** a skeleton while loading. A missing read model shows "No observations yet". A failed fetch keeps the last document and shows the error in the chip.

**Docs:** `collector.md` (the `now.json` fields), `run-the-stack-locally.md` (`dev.py collect` before `up` to see the hero).

## Problem Statement & Context
Freshness matters more than precision: show `Updated 12 min ago from Port Townsend (K0S9)` and degrade visibly when stale. Units default to US (degF, mph, inHg) with a toggle.

- Governing PRD: [`PRD-0005: Now and Next Dashboard`](../../product/accepted/prd-0005-now-and-next-dashboard.md)
- Governing story: [`US-0017`](../../user_stories/accepted/us-0017-serve-the-now-read-model-and-render-the-current-co.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through the published read models, the owner routes and the rendered dashboard (Vitest + Testing Library on components, Playwright with axe on `/`), with recorded fixtures only (ADR-0003, ADR-0020).
2. All unit, BDD, component, e2e and property tests pass; axe reports 0 serious/critical violations.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: Hero shows the latest observation with provenance
  Given an observation recorded 12 minutes ago from `K0S9`
  When the owner opens `/`
  Then the hero shows the temperature in degF and the chip reads `12 min ago · Port Townsend`
```

```gherkin
Scenario: Stale data is flagged
  Given the newest observation is 3 hours old
  When the dashboard renders
  Then the freshness chip uses the warning style and announces `stale` to screen readers
```

```gherkin
Scenario: Today's summary comes from the primary station since local midnight
  Given hourly observations across local midnight with a 3-hour pressure fall of 2.4 hPa
  When the read models are rendered
  Then `now.json` today has the post-midnight high and low, the summed precipitation, and pressure_trend `falling`
```

```gherkin
Scenario: Units toggle and persist
  Given the hero in US units
  When the owner switches to Metric and reloads
  Then temperatures show in degC and wind in m/s
```

## Mutation Testing Scope
- Target module: `src/ingestion/now_summary.py`, at >=80% under Mutmut (ADR-0009). Web logic (`units`, `feelsLike`, `freshness`) is covered by Vitest boundary tables.

## Hypothesis Invariant Properties
- `today.low_c <= today.high_c`, both within the post-midnight readings. A reading before local midnight never contributes, across DST changes.
- `pressure_trend` is `steady` exactly when the absolute tendency is at most 1 hPa.

## Scope & Architectural Invariants
- Target: `web` with a small pure `ingestion` module.
- estimated_lines: 420 (about 120 Python, 300 TypeScript/CSS).
- Touched source files stay strictly under 500 lines (ADR-0002).


- **`now.json` today** (verified 2026-12-25 in prod) has the `primary` and the per-station observations in SI units, with `description`. NWS reports `precip_last_hour_mm` only on some airport METARs, so the precipitation total is null when no hour reported it, never 0.

## Completion Evidence (2026-12-25)

Prod `now.json` (21:33 UTC) has `station_names` and `today` for the primary station: high 8.0 °C, low 4.0 °C, 0.9 mm of rain since local midnight, pressure +1.2 hPa over 3 h, `rising`. No `/api/v1/now` route was added: the hero reads only the read models. `lib/format.ts` was replaced by `lib/units.ts` (TASK-0018 commit). Mutation: `ingestion.now_summary` 84%. Deployed from #45 on 2026-12-25 (the deploy job succeeded; the bundle in the site bucket contains the hero, chart, sky card, outlook and alert dialog). CI passed Vitest and Playwright with axe on Pixel 7 and desktop, light and dark.
