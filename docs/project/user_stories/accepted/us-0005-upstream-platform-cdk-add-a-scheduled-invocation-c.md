---
id: '0005'
title: "Upstream platform-cdk: add a scheduled-invocation construct for container Lambda aliases"
status: Accepted
created: 2026-12-24
persona: "Dev"
target_bc: "infra"
feature: "FEAT-INFR-05"
governing_prd: "PRD-0002"
scenarios:
  - "Schedule targets the live alias, not $LATEST"
  - "Construct release is consumable by SHA"
---

# US-0005 — Upstream platform-cdk: add a scheduled-invocation construct for container Lambda aliases

## Governing PRD
- [`PRD-0002: Low-Cost Serverless Hosting at weather.stephenmccray.com`](../../product/accepted/prd-0002-low-cost-serverless-hosting-at-weather-stephenmccray-com.md)

## User Story

**As** Dev,
**I want** upstream platform-cdk: add a scheduled-invocation construct for container Lambda aliases,
**So that** a dashboard that is always reachable at `weather.stephenmccray.com` and keeps collecting data without a server to babysit.

## Acceptance Criteria

```gherkin
Scenario: Schedule targets the live alias, not $LATEST
  Given a stack composing `createContainerFunction` and `createScheduledInvocation` with `rate(1 hour)`
  When synthesizing the template
  Then one `AWS::Scheduler::Schedule` targets the `live` alias ARN with the given payload and a retry policy

Scenario: Construct release is consumable by SHA
  Given the release SHA recorded in platform-cdk `releases.md`
  When installing it with `npm install --ignore-scripts` in `infra/`
  Then `npx tsc --noEmit` and `npx cdk synth` succeed
```
