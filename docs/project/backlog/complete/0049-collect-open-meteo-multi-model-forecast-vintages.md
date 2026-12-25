---
id: 'TASK-0049'
title: "Collect Open-Meteo multi-model forecast vintages every 3 hours"
status: Complete
prs: ["#32"]
created: 2026-12-25
target_bc: forecasts
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 260
dependencies:
  - TASK-0012
governing_adrs:
  - ADR-0020
  - ADR-0022
  - ADR-0023
governing_prds:
  - PRD-0004
governing_stories:
  - US-0012
mutation_scope:
  - src/providers/open_meteo_normalize.py
---

# TASK-0049: Collect Open-Meteo multi-model forecast vintages every 3 hours

## Summary
This is the second half of the original TASK-0012, split out at refinement. It adds Open-Meteo's models to the vintage store from TASK-0012.

**Provider** (`src/providers/open_meteo.py`, `open_meteo_normalize.py`)
- One multi-model call to `https://api.open-meteo.com/v1/forecast`, at the **town point** (48.09, -122.58), never the home.
- Models: `best_match`, `gfs_hrrr`, `ecmwf_ifs025`, `gem_hrdps_continental`.
- Parameters:
  - `hourly=temperature_2m,dew_point_2m,relative_humidity_2m,precipitation,precipitation_probability,wind_speed_10m,wind_gusts_10m,wind_direction_10m,cloud_cover`
  - `wind_speed_unit=ms`, `timezone=GMT`, `forecast_days=7`
- Columns are suffixed per model (`temperature_2m_gfs_hrrr`). The normalizer splits them into one `Vintage` per model.
- Hours where a model is null for every variable are dropped. HRRR and HRDPS end at about 48 h. On 2026-12-25, 107 of 168 hours were null.
- A recorded fixture `open_meteo.json` (31 KB, sampled 2026-12-25) is served by a fixture transport like the NWS one (ADR-0020).

**Issued time:** Open-Meteo does not report the model run. Each model's `issued_at` is the collection slot (the run time floored to 3 h), and a vintage whose hours are identical to that model's latest stored vintage is skipped. A content hash is stored on `forecast_vintages`, from migration `0003`.

**Collector:** a new source `open-meteo` with a 3 h cadence, about 8 calls a day. That is far under the free tier's 10,000 a day, which is non-commercial only, and this is a personal site. Raw payloads are archived under `raw/open-meteo/`.

**API:** `/api/v1/forecast/hourly` and `/daily` accept `source=open-meteo&model=<model>`, defaulting to `best_match`. An unknown model answers `422`.

**Docs:** `docs/reference/providers.md` (Open-Meteo, terms, models), `collector.md` and `api-endpoints.md`.

## Problem Statement & Context
Comparing NWS with HRRR, ECMWF and the 2.5 km Canadian HRDPS, which is strong over the Salish Sea, is the point of forecast verification (PRD-0008). One multi-model request every 3 h captures all four for about 6 MB a month before pruning (TASK-0034).

- Governing PRD: [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0012`](../../user_stories/accepted/us-0012-append-forecast-vintages-from-nws-and-open-meteo-m.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Verified through `collect()`, the HTTP routes and the normalizer's public functions, with the recorded fixture only (ADR-0003, ADR-0020).
2. All unit, BDD and property tests pass.
3. Touched source files stay strictly under 500 lines (ADR-0002).
4. Docs are updated as listed above.

## Acceptance Criteria

```gherkin
Scenario: One call stores a vintage per model
  Given the recorded Open-Meteo fixture
  When the open-meteo source is collected
  Then four vintages exist, HRRR and HRDPS stop where their values end, and `/api/v1/forecast/hourly?source=open-meteo&model=ecmwf_ifs025` serves 168 hours
```

```gherkin
Scenario: An unchanged model run is not stored twice
  Given the open-meteo source was collected from the fixture
  When it is collected again 3 hours later with the same payload
  Then each model still has one vintage
```

```gherkin
Scenario: The request uses the town point
  Given precise home coordinates are configured
  When the open-meteo source is collected
  Then the request's latitude and longitude are 48.09 and -122.58
```

## Mutation Testing Scope
- Target module: `src/providers/open_meteo_normalize.py`, at >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Splitting by model is lossless: for generated multi-model payloads, every non-null input value appears in exactly one model's vintage at its hour.
- The content hash is order-independent over hours and changes when any value changes.

## Scope & Architectural Invariants
- Target bounded context: `forecasts`, with the adapter in `providers`.
- estimated_lines: 260.
- Touched source files stay strictly under 500 lines (ADR-0002).
- No API key and no secret. The request carries only the town point.

## Completion Evidence (2026-12-25)

Shipped in #32 (deploy run 51836515398), plus the clock fix #34. The deploy skipped Alembic, because platform-ci only watched `alembic/**` and this repo's migrations live in `src/observations/migrations`. A manual `workflow_dispatch` (run 51837286399) applied 0002 and 0003, and platform-ci v0.4.0 (TASK-0034) adds the `migrations-dir` input that prevents a repeat.

- **Location change:** the normalizer is `src/forecasts/open_meteo.py`, not `src/providers/open_meteo_normalize.py`. ADR-0014 does not let `providers` import `forecasts`, so the adapter (`providers/open_meteo.py`) returns raw JSON, the same split as `nws_vintage`.
- **Finding:** Open-Meteo fills the ensemble-derived `precipitation_probability` past a short-range model's end. HRRR had 168 hours of it against 61 of temperature. That field never extends a model's hours, so HRRR and HRDPS stop where their own values end.
- **Tests:** 4 BDD scenarios (one vintage per model, unchanged runs skipped by content hash, the town point only, unknown model `422`), plus lossless split, order-independent hash and slot-flooring properties.
- **Mutation:** `forecasts/open_meteo.py` killed 74 of 79 mutants (94%).
