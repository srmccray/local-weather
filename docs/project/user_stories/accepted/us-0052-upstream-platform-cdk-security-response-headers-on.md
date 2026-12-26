---
id: '0052'
title: "Upstream platform-cdk: security response headers on the edge"
status: Accepted
created: 2026-12-25
persona: "Wren"
target_bc: "infra"
feature: "FEAT-PRIV-08"
governing_prd: "PRD-0010"
scenarios:
  - "Every behaviour carries the policy"
  - "Report-only mode"
  - "Opt-in only"
---

# US-0052 — Upstream platform-cdk: security response headers on the edge

## Governing PRD
- [`PRD-0010: Private Site: Sign In Before Any Weather Is Shown`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)

## User Story

**As** Wren,
**I want** to upstream platform-cdk: security response headers on the edge,
**So that** every site built on platform-cdk can send a CSP and HSTS without patching the distribution.

## Acceptance Criteria

```gherkin
Scenario: Every behaviour carries the policy
  Given createEdgeRouting with securityHeaders and a CSP string
  When the stack is synthesized
  Then the default, cached and API behaviours reference one ResponseHeadersPolicy with that CSP, HSTS, nosniff, the referrer policy and frame denial


Scenario: Report-only mode
  Given securityHeaders with reportOnly
  When the stack is synthesized
  Then the policy sends the CSP as a custom Content-Security-Policy-Report-Only header and no enforcing CSP


Scenario: Opt-in only
  Given an existing consumer without securityHeaders
  When the stack is synthesized
  Then no ResponseHeadersPolicy is created and the template is unchanged
```
