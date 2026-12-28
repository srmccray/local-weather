---
id: '0105'
title: "See stars and falling weather in the sky"
status: Accepted
created: 2026-12-28
persona: "Wren"
target_bc: "web"
feature: "FEAT-WEB-105"
governing_prd: "PRD-0022"
scenarios:
  - "A clear night shows stars"
---

# US-0105 — See stars and falling weather in the sky

## Governing PRD
- [`PRD-0022: Backdrop Review and Enhancement`](../../product/accepted/prd-0022-backdrop-review-and-enhancement.md)

## User Story

**As** Wren,
**I want** stars on a clear night and rain or snow while it falls, behind the page,
**So that** the Live sky looks like the sky outside.

## Acceptance Criteria

```gherkin
Scenario: A clear night shows stars
  Given the Live sky backdrop at night with 10 % cloud
  When the page loads
  Then stars show in the top half of the page
  And under reduced motion they do not twinkle
```
