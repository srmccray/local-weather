---
id: ADR-0018
title: "Composite Storage: Static Read Models, S3 Raw Archive and Neon Postgres"
status: Accepted
domain: "Data"
date: '2026-12-24'
---

# ADR-0018: Composite Storage: Static Read Models, S3 Raw Archive and Neon Postgres

## Status
Accepted

## Context
The collector writes on a schedule, and a scale-to-zero database is billed for every wake (a Neon compute stays up about 5 minutes after each). Collecting every 5 minutes would keep it awake all month (~180 CU-hours); hourly costs ~16 CU-hours. Page views that query the database add wakes and latency. Options compared on 2026-12-24: Neon free/Launch, RDS db.t4g.micro, Aurora Serverless v2 with scale-to-zero, Aurora DSQL, DynamoDB on-demand, and Parquet in S3 with DuckDB.

## Decision
1. **Static read models (TASK-0031):** after each run the collector publishes `now.json`, `hourly.json`, `daily.json` and `alerts.json` to the site bucket behind CloudFront. Public page views never touch the database.
2. **S3 raw archive (TASK-0032):** every provider payload is stored gzip-compressed and date-partitioned, moved to Glacier Instant Retrieval after 90 days. It is the permanent, replayable record.
3. **Neon Postgres, free plan:** holds compact, rebuildable query data (observations, pruned forecast vintages, alerts, daily rollups, normals). Docker Postgres 16 locally and SQLite for fast tests; UTC `timestamptz`.
4. **One database wake per hour:** the collector writes everything in one batched transaction. The 15-minute alert poller (TASK-0033) writes only when alerts change.
5. **Bounded storage:** forecast vintages are pruned to verification lead times after 30 days (TASK-0034); ERA5 history is daily-only in Neon, hourly in S3.
6. **Storage behind ports:** repositories hide the database so a move to Aurora DSQL stays contained.
7. **Rejected:** RDS (always on, ~$14-18/month, needs a public endpoint or a VPC with NAT) and Aurora Serverless v2 (~15 s resume and a VPC). **Fallback:** Aurora DSQL ($0 idle, no VPC, IAM auth) if SPIKE-0002 shows Neon misses its targets. **Deferred:** DynamoDB as a 48-hour sensor buffer when home sensors arrive (PRD-0009).

## Consequences
- Projected year 1: about 16-20 CU-hours and under 0.3 GB on Neon (free plan), plus a few cents of S3.
- The public dashboard stays fast and available even when Lambda or Neon is cold or down.
- Two stores to keep consistent; the read models and the database are both derived from the archive.
- **Measured by SPIKE-0002 (see [ADR-0024](adr-0024-composite-storage-static-read-models-s3-raw-archive-and-neon-postgres-measured.md)):** ≈17 CU-h a month, ≈0.1 GB in year 1 and $0. The in-region cold wake is p50 0.86 s (max 1.76 s). The decision stands, and DSQL stays a fallback.
