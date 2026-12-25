---
id: 'TASK-0032'
title: "Archive raw provider payloads to S3 and replay them to rebuild the database"
status: Complete
prs:
  - '5'
created: 2026-12-24
target_bc: ingestion
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 280
dependencies:
  - TASK-0009
  - TASK-0010
governing_adrs:
  - ADR-0018
  - ADR-0023
  - ADR-0017
governing_prds:
  - PRD-0004
governing_stories:
  - US-0032
mutation_scope:
  - src/ingestion/archive_keys.py
---

# TASK-0032: Archive raw provider payloads to S3 and replay them to rebuild the database

## Summary
Add a `PayloadArchive` port with a local-filesystem adapter (dev/tests) and an S3 adapter, selected by `ARCHIVE_URL` (`file://` or `s3://`). Store every provider response gzip-compressed at `raw/<provider>/<yyyy>/<mm>/<dd>/<fetched_at>.json.gz` with fetch metadata, in one batched object per provider per run, with a lifecycle rule to Glacier Instant Retrieval after 90 days. Add `uv run python scripts/replay.py --since` to rebuild observations from the archive (vintages and alerts join replay when TASK-0012/TASK-0013 land). The bucket itself and its lifecycle rule are provisioned in TASK-0006.

## Problem Statement & Context
S3 is the permanent record (ADR-0023); Neon holds only compact, rebuildable data. Use a platform-cdk construct for the archive bucket if one exists, else propose one upstream rather than hand-rolling security settings.

- Governing PRD: [`PRD-0004: Public Weather Data Accumulation`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0032`](../../user_stories/accepted/us-0032-archive-raw-provider-payloads-to-s3-and-replay-the.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Every provider fetch is archived
  Given `ARCHIVE_URL` pointing at a local directory and the NWS fixture adapter
  When observations for `K0S9` are fetched through the archiving wrapper
  Then one gzip object exists under today's `raw/nws/` prefix and decompresses to the fetched payload

Scenario: Replay rebuilds an empty database
  Given an archive of 7 days of payloads and an empty database
  When running `scripts/replay.py --since 7d`
  Then observation counts equal those of the original database
```

## Mutation Testing Scope
- Target module: `src/ingestion/archive_keys.py`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Archive keys sort chronologically and are unique for any set of fetch timestamps.

## Scope & Architectural Invariants
- Target Bounded Context: `ingestion` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 280
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Completion Evidence
- Group C, PR #5, commit `8f62733`. Gzip payloads are archived deterministically to `file://` or `s3://` through an httpx response hook, and `scripts/replay.py` rebuilds the observations.
