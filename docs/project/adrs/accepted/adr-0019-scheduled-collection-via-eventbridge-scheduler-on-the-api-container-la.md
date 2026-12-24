---
id: ADR-0019
title: "Scheduled Collection via EventBridge Scheduler on the API Container Lambda"
status: Accepted
domain: "Infrastructure"
date: '2026-12-24'
---

# ADR-0019: Scheduled Collection via EventBridge Scheduler on the API Container Lambda

## Status
Accepted

## Context
A separate collector function would double image builds and deploy wiring. The API Lambda can dispatch scheduler events by payload.

## Decision
1. Two EventBridge Scheduler schedules invoke the `live` alias: hourly `{"job": "collect"}` (the only regular database wake) and every 15 minutes `{"job": "poll-alerts"}` (database only on change). The handler routes scheduler events to `ingestion` and HTTP events to FastAPI.
2. The construct is added to platform-cdk first (TASK-0005).

## Consequences
- Collector code ships and rolls back with the API.
- The construct itself ships in platform-cdk first (TASK-0005); until then the schedule cannot be deployed.
