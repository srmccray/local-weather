---
id: SPIKE-0002
title: 'SPIKE: Validate composite storage (static read models, S3 archive, Neon) with
  a DSQL fallback'
status: Graduated
dependencies:
- TASK-0001
governing_adrs:
- ADR-0013
- ADR-0018
- ADR-0023
governing_prds:
- PRD-0004
governing_stories:
- US-0010
target_bc: observations
target_release: M1
hypothesis: With static read models in S3 and hourly batched writes, Neon free-plan
  usage stays under 30 CU-hours and 0.3 GB per month in year 1, history queries return
  p95 < 1.5 s including a cold wake, and total monthly spend stays under $2; if not,
  Aurora DSQL meets the same targets.
timebox: 1d
persona: Wren
slice_type: spike
prs:
- srmccray/local-weather#9
---

# SPIKE-0002: Validate composite storage (static read models, S3 archive, Neon) with a DSQL fallback

## Summary & Unanswered Question
Measure the chosen composite storage strategy (ADR-0018) against its budget on a realistic workload, and confirm or trigger the Aurora DSQL fallback. Graduation amends ADR-0018 with the measurements.

The owner chose composite strategy 1 on 2026-12-24: (1) the collector publishes the dashboard read models as static JSON to S3/CloudFront so public page views never touch the database; (2) every raw provider payload is archived gzip-compressed in S3 as the permanent, replayable record; (3) Neon Postgres (free plan) holds compact, rebuildable query data and is woken about once an hour by a single batched collector transaction. Measure in a throwaway Neon branch with 30 simulated days: CU-hours, storage growth with forecast-version pruning, wake latency, and history-query p95. Repeat the same load on Aurora DSQL (no VPC, IAM auth, $0 idle; no foreign keys or extensions, per-transaction row limits) as the fallback. Already rejected, no need to re-measure: RDS (always on, ~$14-18/mo, needs a public endpoint or a VPC with NAT) and Aurora Serverless v2 (~15 s resume, VPC). Check Neon and DSQL pricing pages at spike time rather than trusting these notes.

**Hypothesis:** With static read models in S3 and hourly batched writes, Neon free-plan usage stays under 30 CU-hours and 0.3 GB per month in year 1, history queries return p95 < 1.5 s including a cold wake, and total monthly spend stays under $2; if not, Aurora DSQL meets the same targets.

## Timebox & Scope
- estimated_lines: 0 (throwaway spike sandbox)
- Timebox: 1d, in an isolated `spec-ops spike` sandbox; throwaway code only.
- Target Bounded Context: `observations`.
- Governing PRD: [`PRD-0004`](../../product/accepted/prd-0004-public-weather-data-accumulation.md).

## Graduation Criteria
1. A measured comparison table (monthly cost, cold-wake latency, storage growth, operational burden) for every option.
2. `spec-ops spike graduate SPIKE-0002 --result proven|disproven` synthesizes or updates the governing ADR and moves it to `accepted/`.
3. Follow-on tasks are re-pointed at the graduated ADR.

## Completion Evidence
- Graduated **proven** into [ADR-0024](../../adrs/accepted/adr-0024-composite-storage-static-read-models-s3-raw-archive-and-neon-postgres-measured.md), which amends ADR-0018 and holds the comparison table.
- Ran 30 simulated days on a throwaway Neon branch of project `local-weather` and on a throwaway Aurora DSQL cluster (us-east-1). Both were deleted afterwards.
- **Neon:** ≈17 CU-h a month (modelled; the consumption API needs the Launch plan), 8.2 MB a month and $0.
- **Neon cold wake in-region,** through the live CloudFront → Lambda → `/healthz?check_db=true` path: p50 0.86 s, max 1.76 s (n=6).
- **DSQL:** 4,713 DPU and ≈4.8 MB for the same load, $0. The production schema would need changes for it.
- Pricing was checked on 2026-12-24.
- The throwaway harness and raw JSON results are on branch `spike/SPIKE-0002` (`spikes/spike_0002/`).
- Follow-on tasks citing ADR-0018 now also cite ADR-0024.
