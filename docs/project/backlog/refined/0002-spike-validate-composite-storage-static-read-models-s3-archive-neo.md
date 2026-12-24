---
id: 'SPIKE-0002'
title: "SPIKE: Validate composite storage (static read models, S3 archive, Neon) with a DSQL fallback"
status: Refined
created: 2026-12-24
target_bc: observations
target_release: M1
slice_type: spike
persona: "Wren"
expected_lines: 0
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
hypothesis: "With static read models in S3 and hourly batched writes, Neon free-plan usage stays under 30 CU-hours and 0.3 GB per month in year 1, history queries return p95 < 1.5 s including a cold wake, and total monthly spend stays under $2; if not, Aurora DSQL meets the same targets."
timebox: "1d"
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
