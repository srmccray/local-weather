# SPIKE-0002 findings (2026-12-24/25)

Throwaway harness: `harness.py`, `measure_neon.py` and `measure_dsql.py`. The load is 30 simulated days of hourly collector batches:
- Observations for K0S9, KNUW and KPAE at a 20-minute cadence: 18 records an hour, 9 of them re-fetched. These go through the real `ObservationStore`.
- One 156-period hourly forecast vintage an hour, pruned to 6-hourly vintages after 48 h.

Neon ran on a throwaway branch of project `local-weather` (`aws-us-east-1`, 0.25 CU, Postgres 18); the branch was deleted afterwards. DSQL ran on a throwaway cluster in `us-east-1`, also deleted afterwards.

| Measure (30 simulated days) | Neon (free plan) | Aurora DSQL |
|---|---|---|
| Batch write p50 / p95, laptop → us-east-1 | 1441 / 1669 ms | 936 / 1103 ms |
| History query (30-day daily rollup) warm p50 / p95, laptop | 561 / 613 ms | 310 / 353 ms |
| Cold path, laptop: Neon wake + `SELECT 1` p95; DSQL fresh TLS/IAM connection + query p95 | 3055 ms | 1167 ms |
| **Cold wake in-region:** live CloudFront → Lambda → Neon suspended → `SELECT 1`, n=6 | p50 0.86 s, max 1.76 s (warm 0.21 s) | no suspend state |
| Storage after 30 days | 8.2 MB of tables (2.2 MB observations, 5.9 MB forecasts, 0.1 MB ledger) on a ~30 MB empty-database baseline | ≈4.8 MB `ClusterStorageSize` |
| Rows | 6,489 observations, 25,116 forecast periods | same |
| Billed compute | Modelled: 720 wakes × ~301 s × 0.25 CU ≈ 15.1 CU-h, plus the daily canary check ≈ 0.6, plus owner sessions ≈ 1.3: **≈ 17 CU-h/month** | **4,713 DPU** (CloudWatch `TotalDPU`, including the dry run) |
| Monthly cost | $0: free plan allows 100 CU-h and 1 GB per project | $0: 100k DPU and 1 GB free a month, then $8 per million DPU and $0.33/GB-month |
| Schema compatibility | Production schema as-is (Alembic) | Needs changes: no `JSON` columns (`qc` stored as text), no `SERIAL` (UUID run ids), one DDL statement per transaction, `CREATE INDEX ASYNC` |
| Operational burden | Neon account and CLI; connection URL in SSM; scale-to-zero | IAM token on every connect (15-minute expiry), no extensions, and per-transaction row limits (fine for these batches) |

Pricing was checked on 2026-12-24. Neon's free plan is 100 CU-h and 1 GB per project (20 GB in total); when exhausted, compute suspends until the next period. DSQL's free tier is 100k DPU and 1 GB a month.

The Neon consumption API needs the Launch plan, so CU-hours are modelled from Neon's documented 5-minute autosuspend at the fixed 0.25 CU size, using the measured batch durations.

## Verdict
**Proven for Neon:**
- Compute is ≈17 CU-h/month against the 30 CU-h target and the 100 CU-h free allowance.
- Year-1 storage is ≈0.1 GB (8 MB a month, before TASK-0034's 30-day forecast pruning) against the 0.3 GB target.
- Spend is $0 (plus S3 cents) against the $2 target.
- Cold-wake history latency **mostly** meets p95 < 1.5 s in-region: p50 0.86 s, but 1 of 6 samples took 1.76 s.

Public pages never wait on the database: they read static models (TASK-0031). So the cold path only affects owner history views, which TASK-0025's rollups can also serve statically.

**DSQL is not needed.** It stays a viable fallback (no cold start, $0 at this load), at the cost of the schema changes above.

**Separate finding:** a cold *Lambda* start (967 MB image) took 14.5 s on the first request after deploy. That does not affect public pages, which come from CloudFront and S3, but it is worth a follow-up to slim the image (boto3 is already in the Lambda base image).
