---
id: '0053'
title: "Enforce a Content Security Policy on the site"
status: Accepted
created: 2026-12-25
persona: "Wren"
target_bc: "web"
feature: "FEAT-PRIV-09"
governing_prd: "PRD-0010"
scenarios:
  - "Every page loads under the enforced policy"
  - "Radar still loads"
  - "Prod sends the headers"
---

# US-0053 — Enforce a Content Security Policy on the site

## Governing PRD
- [`PRD-0010: Private Site: Sign In Before Any Weather Is Shown`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)

## User Story

**As** Wren,
**I want** to enforce a Content Security Policy on the site,
**So that** an injected script cannot load or send anything outside the site and the radar host.

## Acceptance Criteria

```gherkin
Scenario: Every page loads under the enforced policy
  Given the dev and preview servers send the policy from csp.json
  When the Playwright suite runs
  Then no test page reports a securitypolicyviolation


Scenario: Radar still loads
  Given the enforced policy
  When the radar card plays
  Then the RainViewer index and tiles load and no violation is reported


Scenario: Prod sends the headers
  Given the deployed stack
  When an unsigned request is made for /api/v1/healthz and a signed one for /
  Then both responses carry the CSP, HSTS, nosniff, the referrer policy and frame denial
```
