---
id: '0002'
title: Low-Cost Serverless Hosting at weather.stephenmccray.com
status: Accepted
created: 2026-12-24
target_persona: Wren
component: infra
---

# PRD-0002 — Low-Cost Serverless Hosting at weather.stephenmccray.com

## Who this is for

- **Wren**: a dashboard that is always reachable at `weather.stephenmccray.com` and keeps collecting data without a server to babysit.

## What the person cannot do today

- No hosting, no scheduled collection, and platform-cdk has no construct for timed invocations.

## What good looks like

1. ARM64 container Lambda, HTTP API, CloudFront + private S3, SSM secrets and ApiMonitoring composed from SHA-pinned `platform-cdk` defaults (ADR-0017).
2. One EventBridge Scheduler schedule invokes the collector on the `live` alias (ADR-0019), added upstream in platform-cdk first.
3. Deploys, canary and docs publish through platform-ci reusable workflows.

## What this does not do

- Multi-region, VPCs or NAT gateways.
- Always-on compute.

## Checkable Outcomes

1. Monthly AWS + database spend stays under $2 with the collector running (target ~$0-$1).
2. A push to `main` deploys reproducibly with migrations, smoke check and alias rollback.
3. `cdk diff` on every infra PR shows 0 unintended replacements.

## Linked User Stories

- [`US-0045`](../../user_stories/accepted/us-0045-slim-the-lambda-image-so-cold-starts-fit-the-colle.md)
- [`US-0005`: Upstream platform-cdk: add a scheduled-invocation construct for container Lambda aliases](../../user_stories/accepted/us-0005-upstream-platform-cdk-add-a-scheduled-invocation-c.md)
- [`US-0006`: Compose WeatherStack from SHA-pinned platform-cdk at weather.stephenmccray.com](../../user_stories/accepted/us-0006-compose-weatherstack-from-sha-pinned-platform-cdk.md)
- [`US-0054`: Upstream platform-ci: revalidate named static files](../../user_stories/accepted/us-0054-upstream-platform-ci-revalidate-named-static-files.md)

## Implementing Backlog Tasks

- [`TASK-0005`: Upstream platform-cdk: add a scheduled-invocation construct for container Lambda aliases](../../backlog/complete/0005-upstream-platform-cdk-add-a-scheduled-invocation-construct-f.md)
- [`TASK-0006`: Compose WeatherStack from SHA-pinned platform-cdk at weather.stephenmccray.com](../../backlog/complete/0006-compose-weatherstack-from-sha-pinned-platform-cdk-at-weather.md)
- [`TASK-0045`: Slim the Lambda image so cold starts fit the collector and sign-in budgets](../../backlog/complete/0045-slim-the-lambda-image-so-cold-starts-fit-the-colle.md)
