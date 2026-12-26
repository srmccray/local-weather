---
id: '0055'
title: "Serve the PWA manifest, icons and worker without long-lived caching"
status: Accepted
created: 2026-12-25
persona: "Quinn"
target_bc: "web"
feature: "FEAT-WEB-55"
governing_prd: "PRD-0005"
scenarios:
  - "Worker, manifest and icons revalidate in prod"
---

# US-0055 — Serve the PWA manifest, icons and worker without long-lived caching

## Governing PRD
- [`PRD-0005: Now and Next Dashboard`](../../product/accepted/prd-0005-now-and-next-dashboard.md)

## User Story

**As** Quinn,
**I want** to serve the PWA manifest, icons and worker without long-lived caching,
**So that** a new icon or manifest reaches the installed app on the next load.

## Acceptance Criteria

```gherkin
Scenario: Worker, manifest and icons revalidate in prod
  Given the deploy from this task
  When the site bucket objects are inspected
  Then sw.js, manifest.webmanifest and icons/* are no-cache and assets/* stay immutable
```
