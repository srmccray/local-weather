---
id: '0004'
title: Public Weather Data Accumulation
status: Accepted
created: 2026-12-24
target_persona: Wren
component: ingestion
---

# PRD-0004 — Public Weather Data Accumulation

## Who this is for

- **Wren**: a growing, trustworthy local record of observations, forecasts, alerts, tides and air quality for Greenbank.

## What the person cannot do today

- Free public data exists (NWS, Open-Meteo, NOAA CO-OPS, ACIS, CoCoRaHS) but nothing collects or keeps it.

## What good looks like

1. Providers sit behind ports with recorded fixtures and normalized SI/UTC values with provenance (ADR-0020, ADR-0022).
2. Collection is scheduled, idempotent, logged in a run ledger and tolerant of single-provider failure.
3. Raw payloads and forecast vintages are append-only so read models can be rebuilt (ADR-0023).
4. Composite storage: static JSON read models for the public page, an S3 raw archive, and Neon woken about once an hour (ADR-0018).

## What this does not do

- Paid data feeds.
- Scraping websites without an API.

## Checkable Outcomes

1. Hourly observations from at least two nearby stations are recorded with >= 98% of hours present over 30 days.
2. Every forecast issuance is stored as a vintage; none are overwritten.
3. A provider outage marks that source stale without failing the run.
4. Neon usage stays under 30 CU-hours and 0.3 GB per month in year 1.

## Linked User Stories

- [`US-0044`](../../user_stories/accepted/us-0044-alarm-when-collection-fails-or-a-source-goes-stale.md)
- [`US-0043`](../../user_stories/accepted/us-0043-provision-the-raw-archive-bucket-and-the-collector.md)
- [`US-0009`: Add the NWS provider adapter behind WeatherSourcePort with recorded fixtures](../../user_stories/accepted/us-0009-add-the-nws-provider-adapter-behind-weathersourcep.md)
- [`US-0010`: Create the observation time-series store with idempotent ingest and a run ledger](../../user_stories/accepted/us-0010-create-the-observation-time-series-store-with-idem.md)
- [`US-0011`: Run the scheduled collector for nearby station observations and surface data freshness](../../user_stories/accepted/us-0011-run-the-scheduled-collector-for-nearby-station-obs.md)
- [`US-0012`: Append forecast vintages from NWS and Open-Meteo models](../../user_stories/accepted/us-0012-append-forecast-vintages-from-nws-and-open-meteo-m.md)
- [`US-0013`: Ingest NWS alerts for Island County and Admiralty Inlet with history](../../user_stories/accepted/us-0013-ingest-nws-alerts-for-island-county-and-admiralty.md)
- [`US-0015`: Ingest air quality and wildfire smoke indicators](../../user_stories/accepted/us-0015-ingest-air-quality-and-wildfire-smoke-indicators.md)
- [`US-0031`: Publish dashboard read models as static JSON to S3 behind CloudFront after each collection](../../user_stories/accepted/us-0031-publish-dashboard-read-models-as-static-json-to-s3.md)
- [`US-0032`: Archive raw provider payloads to S3 and replay them to rebuild the database](../../user_stories/accepted/us-0032-archive-raw-provider-payloads-to-s3-and-replay-the.md)
- [`US-0033`: Poll NWS alerts every 15 minutes without waking the database](../../user_stories/accepted/us-0033-poll-nws-alerts-every-15-minutes-without-waking-th.md)
- [`US-0034`: Prune forecast versions to verification lead times after 30 days](../../user_stories/accepted/us-0034-prune-forecast-versions-to-verification-lead-times.md)
- [`US-0051`: Alarm when the history record has gaps](../../user_stories/accepted/us-0051-alarm-when-the-history-record-has-gaps.md)

## Implementing Backlog Tasks

- [`SPIKE-0002`: Validate composite storage (static read models, S3 archive, Neon) with a DSQL fallback](../../backlog/complete/0002-spike-validate-composite-storage-static-read-models-s3-archive-neo.md)
- [`TASK-0009`: Add the NWS provider adapter behind WeatherSourcePort with recorded fixtures](../../backlog/complete/0009-add-the-nws-provider-adapter-behind-weathersourceport-with-r.md)
- [`TASK-0010`: Create the observation time-series store with idempotent ingest and a run ledger](../../backlog/complete/0010-create-the-observation-time-series-store-with-idempotent-ing.md)
- [`TASK-0011`: Run the scheduled collector for nearby station observations and surface data freshness](../../backlog/complete/0011-run-the-scheduled-collector-for-nearby-station-observations.md)
- [`TASK-0012`: Append forecast vintages from NWS and Open-Meteo models](../../backlog/complete/0012-append-forecast-vintages-from-nws-and-open-meteo-models.md)
- [`TASK-0013`: Ingest NWS alerts for Island County and Admiralty Inlet with history](../../backlog/complete/0013-ingest-nws-alerts-for-island-county-and-admiralty-inlet-with.md)
- [`TASK-0015`: Ingest air quality and wildfire smoke indicators](../../backlog/complete/0015-ingest-air-quality-and-wildfire-smoke-indicators.md)
- [`TASK-0031`: Publish dashboard read models as static JSON to S3 behind CloudFront after each collection](../../backlog/complete/0031-publish-dashboard-read-models-as-static-json-to-s3-behind-cl.md)
- [`TASK-0032`: Archive raw provider payloads to S3 and replay them to rebuild the database](../../backlog/complete/0032-archive-raw-provider-payloads-to-s3-and-replay-them-to-rebui.md)
- [`TASK-0033`: Poll NWS alerts every 15 minutes without waking the database](../../backlog/complete/0033-poll-nws-alerts-every-15-minutes-without-waking-the-database.md)
- [`TASK-0034`: Prune forecast versions to verification lead times after 30 days](../../backlog/complete/0034-prune-forecast-versions-to-verification-lead-times-after-30.md)
- [`TASK-0043`: Provision the raw archive bucket and the collector's AWS permissions](../../backlog/complete/0043-provision-the-raw-archive-bucket-and-the-collector.md)
- [`TASK-0044`: Alarm when collection fails or a source goes stale](../../backlog/complete/0044-alarm-when-collection-fails-or-a-source-goes-stale.md)
