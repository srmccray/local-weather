---
id: 'TASK-0079'
title: "Add the raw record viewer and CSV export with the location redactor"
status: Complete
prs: ["#78", "#80"]
created: 2026-12-27
target_bc: composition
target_release: M10
slice_type: feat
persona: "Wren"
expected_lines: 360
dependencies:
  - TASK-0077
governing_adrs:
  - ADR-0028
  - ADR-0021
  - ADR-0003
  - ADR-0009
governing_prds:
  - PRD-0016
governing_stories:
  - US-0079
mutation_scope:
  - src/composition/redact.py
---

# TASK-0079: Add the raw record viewer and CSV export with the location redactor

## Summary
Provenance and export, with the home position never leaving the server:

- **Redactor.** `composition/redact.py` provides `redact(value, home)`, which walks any JSON-like value:
  - it drops the keys `latitude`, `longitude`, `lat`, `lon`, `elevation` and `geometry` (case-insensitive)
  - it rewrites coordinate-bearing URLs (`/points/{lat},{lon}`, `latitude=` and `longitude=`, `lat=` and `lon=`) to the town-level point
  - it then fails closed: any remaining number within 0.0005 of the home latitude or longitude raises `LocationLeak`, and the route answers `500` and logs the field path only
- **Record route.** `GET /api/v1/records?station=&at=` returns the stored observation row for that time, with its `fetched_at`, `revision`, `qc` and the ingestion run. It includes the archived payload when the archive holds it (`S3Archive` key by provider and time), redacted.
- **Export route.** `GET /api/v1/export.csv?variable=&station=…&from=&to=` streams the rows in view (raw, not bucketed, at most 50,000), through the same redactor, with `Content-Disposition: attachment`.
- **Web.**
  - Clicking or pressing Enter on a point opens `explore/RecordSheet.tsx`, the day-sheet pattern from TASK-0070.
  - An "Export CSV" button carries the current view.

**Docs:**
- `data-explorer.md`: provenance and export
- `SECURITY.md`: the redactor as a control under ADR-0021

## Problem Statement & Context
A surprising value can't be checked against what the provider sent. Raw payloads echo the precise request position (NWS `/points`, Open-Meteo `latitude` and `elevation`), so any raw view is a location leak unless one redactor fails closed (PRD-0016 checkable outcome 3, ADR-0021).

## Definition of Done (Blackbox Frontdoor TDD)
- `tests/features/explorer_raw.feature`: records and export through the app with recorded archive fixtures. The fixtures use a synthetic "precise" point configured in test settings (never the real one).
- A test scans every field of every exported row and record for the configured precise coordinates.
- Hypothesis: `redact` is idempotent, never returns a dropped key at any depth, and any value tree containing the home coordinates either comes back without them or raises `LocationLeak`.
- Mutation score of at least 80% on `composition/redact.py`.
- Playwright: open a record from a point, export, and axe.

## Acceptance Criteria

```gherkin
Scenario: Exports never carry the home position
  Given archived NWS and Open-Meteo payloads that echo the precise request position
  When Wren views a raw record and exports the current view as CSV
  Then no field in the record or the export holds the precise latitude, longitude or elevation
  And coordinate-bearing URLs show the town-level point instead
```

```gherkin
Scenario: A point opens its provenance
  Given the KPAE temperature panel
  When Wren activates a point
  Then the record sheet shows the stored row, its fetch time, revision and QC, and the run that ingested it
```

## Mutation Testing Scope
- `src/composition/redact.py` at 80% or more (ADR-0009).

## Hypothesis Invariant Properties
- `redact` is idempotent, removes the dropped keys at every depth, and never lets a home-coordinate number through.

## Scope & Architectural Invariants
- Target Bounded Context: `composition`. Pure logic lives in `analytics` or `web/src/explore`; routes live in `composition` (ADR-0007).
- Estimated Implementation Diff: about 360 lines.
- No new dependencies. Charts are hand-made SVG (ADR-0016).
- No precise home position in any response, log or fixture (ADR-0021).
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Research Notes
- SPIKE-0074 (which payloads echo the position). ADR-0021.

## Completion Evidence (2026-12-28)

Shipped in #78 (`feat(composition): add the raw record viewer and CSV export behind a location redactor`), with the session fix in #80.

**Prod check (2026-12-28):**
- 10 of 10 records (5 KPAE, 5 C1035) returned 200, each with its ingestion run and the archived NWS payload.
- **0** values near the home position across all records.
- A 7-day, two-station CSV export returned 1,055 rows with `Content-Disposition: attachment` and **0** leaks.

**Tests.**
- The BDD uses a synthetic precise point and scans every field of a record and an export.
- A leak hidden in free text answers 500, and the log names the field path only.
- Mutation score: `composition/redact.py` 121/124.

**Deviations.**
- The redactor also rewrites `elevation=` query values.
- Stored measurement columns skip the numeric proximity check; their strings are still checked.

**Docs.** SECURITY.md §6 documents the control.
