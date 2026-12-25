---
id: ADR-0024
title: "Composite Storage: Static Read Models, S3 Raw Archive and Neon Postgres (measured)"
status: Accepted
domain: "Data"
date: '2026-12-25'
---

# ADR-0024: Composite Storage: Static Read Models, S3 Raw Archive and Neon Postgres (measured)

## Status
Accepted. This amends [ADR-0018](adr-0018-composite-storage-static-read-models-s3-raw-archive-and-neon-postgres.md) with the measurements from SPIKE-0002.

## Context
ADR-0018 chose composite strategy 1 (static read models, an S3 raw archive, and Neon on the free plan woken once an hour). SPIKE-0002 tested its hypothesis:
- Neon stays under 30 CU-h and 0.3 GB a month in year 1.
- History queries meet p95 < 1.5 s including a cold wake.
- Spend stays under $2 a month.
- If any of these fails, Aurora DSQL is the fallback.

The spike ran 30 simulated days of hourly collector batches:
- **Observations:** K0S9, KNUW and KPAE at a 20-minute cadence, through the real `ObservationStore`.
- **Forecasts:** one 156-period hourly vintage an hour, pruned to 6-hourly vintages after 48 h.

It ran on a throwaway Neon branch of the production project (`aws-us-east-1`, 0.25 CU, Postgres 18) and on a throwaway Aurora DSQL cluster. Both were deleted afterwards. The harness and raw results are on branch `spike/SPIKE-0002` (`spikes/spike_0002/`). Pricing was checked on 2026-12-24.

| Measure (30 simulated days) | Neon (free plan) | Aurora DSQL |
|---|---|---|
| Batch write p50 / p95 (laptop → us-east-1) | 1441 / 1669 ms | 936 / 1103 ms |
| 30-day history rollup, warm p50 / p95 (laptop) | 561 / 613 ms | 310 / 353 ms |
| Cold path p95 (laptop): Neon wake + `SELECT 1`; DSQL new TLS/IAM connection + query | 3055 ms | 1167 ms |
| **Cold wake in-region:** CloudFront → Lambda → suspended Neon → `SELECT 1` (n=6) | p50 0.86 s, max 1.76 s (warm 0.21 s) | no suspend state |
| Storage after 30 days | 8.2 MB of tables on a ~30 MB empty-database baseline | ≈4.8 MB |
| Billed compute per month | ≈17 CU-h, modelled* | 4,713 DPU, measured (CloudWatch `TotalDPU`) |
| Monthly cost | $0 (free: 100 CU-h and 1 GB per project) | $0 (free: 100k DPU and 1 GB; then $8 per million DPU and $0.33/GB-month) |
| Schema | Production Alembic schema as-is | Needs changes: no `JSON` columns, no `SERIAL`, one DDL per transaction, `CREATE INDEX ASYNC` |

*The CU-h figure comes from 720 hourly wakes, each costing Neon's documented 5-minute autosuspend at 0.25 CU plus the measured batch time (≈15.1 CU-h), plus a daily canary database check (≈0.6) and owner sessions (≈1.3). The Neon consumption API needs the Launch plan, so it could not be read directly.

## Decision
1. **Keep Neon (ADR-0018) on the free plan.** Compute is ≈17 CU-h a month against the 30 CU-h target (the free allowance is 100). Year-1 storage is ≈0.1 GB against 0.3 GB, and spend is $0 plus S3 cents against $2.
2. **Cold-wake latency is acceptable because no public page waits on it.** Public pages read static models (TASK-0031). Owner history views get p50 0.86 s in-region, but the slowest of 6 samples took 1.76 s, above the 1.5 s p95 target. TASK-0025 should publish its rollups statically as well, so the cold path stays rare.
3. **Aurora DSQL is not adopted.** It remains the measured fallback: no cold start and $0 at this load. Adopting it would cost the schema changes above, an IAM token on every connection, and no extensions. The storage ports (ADR-0018 §6) keep that move contained.
4. **Revisit** if collection runs more often than every 15 minutes (≈60 CU-h a month, still under the free 100), or if Neon changes its free-plan terms. When compute is exhausted, Neon suspends it until the next period, and the static read models keep serving.

## Consequences
- The hypothesis is proven on cost, compute and storage. Latency meets the target only partly, and only owner views are exposed to it.
- **Separate finding:** the first request after a deploy hit a cold *Lambda* start of 14.5 s (a 967 MB image). Public pages are unaffected because they come from CloudFront and S3. Slimming the image (boto3 already ships in the Lambda base) is a follow-up candidate.
