---
id: '0020'
title: "Make the dashboard an installable PWA with offline last-known snapshot"
status: Accepted
created: 2026-12-24
persona: "Quinn"
target_bc: "web"
feature: "FEAT-WEB-20"
governing_prd: "PRD-0005"
scenarios:
  - "Offline launch shows the last snapshot"
  - "Cold wake shows skeletons, not blanks"
---

# US-0020 — Make the dashboard an installable PWA with offline last-known snapshot

## Governing PRD
- [`PRD-0005: Now and Next Dashboard`](../../product/accepted/prd-0005-now-and-next-dashboard.md)

## User Story

**As** Quinn,
**I want** make the dashboard an installable PWA with offline last-known snapshot,
**So that** a phone-first glance at what it is like outside and what is coming in the next two days.

## Acceptance Criteria

```gherkin
Scenario: Offline launch shows the last snapshot
  Given the dashboard was loaded once online
  When the browser goes offline and reloads
  Then the last snapshot renders with an offline notice and its timestamp

Scenario: Cold wake shows skeletons, not blanks
  Given the API responds after 2 seconds
  When the dashboard loads
  Then skeleton placeholders render within 100 ms and are replaced on response
```
