---
id: 'TASK-0037'
title: "Upstream platform-ci: smoke-check and canary support for sign-in-gated sites"
status: Complete
prs: ["platform-ci#1", "platform-ci#2"]
created: 2026-12-25
target_bc: infra
target_release: M3
slice_type: upstream
persona: "Dev"
expected_lines: 150
dependencies: []
governing_adrs:
  - ADR-0017
governing_prds:
  - PRD-0010
governing_stories:
  - US-0037
mutation_scope:
  - src/platform_ci/scaffold/smoke.py (platform-ci)
---

# TASK-0037: Upstream platform-ci: smoke-check and canary support for sign-in-gated sites

## Summary
Add `--spa-expect-redirect <path-prefix>` to `platform-ci smoke-check`. With it, the `spa_html` check requests `/` **without following redirects** and passes only on a `302`/`303` whose `Location` starts with the prefix, such as `/api/v1/auth/login`.

Expose the flag as a `smoke-spa-expect-redirect` input on `reusable-deploy-serverless.yml` and `reusable-canary.yml`. Today both always run the SPA check.

## Problem Statement & Context
There are two ways it goes wrong today:
- **It can pass by accident.** `validate_spa_html` requires `200` with an HTML body, and the client follows redirects. A gated `/` would bounce through `/api/v1/auth/login` and identity-service to Google's sign-in page, which returns `200` HTML, so the check would pass for the wrong reason.
- **It can fail every run.** If the redirect is not followed, the check fails on every deploy and rolls back the live alias.

`--no-spa` exists on the CLI but not on the reusable workflows, and dropping the check would lose the CloudFront-to-S3 signal.

- Governing PRD: [`PRD-0010`](../../product/accepted/prd-0010-private-site-sign-in-before-any-weather-is-shown.md)
- Governing story: [`US-0037`](../../user_stories/accepted/us-0037-upstream-platform-ci-smoke-check-and-canary-suppor.md)
- Persona: Dev

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands, synthesized templates or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command, secret or convention.

## Acceptance Criteria

```gherkin
Scenario: Gated root passes when it redirects to the login route
  Given a server whose `/` answers `302` to `/api/v1/auth/login?return_to=%2F`
  When `platform-ci smoke-check --base-url <url> --spa-expect-redirect /api/v1/auth/login` runs
  Then the `spa_html` check passes without requesting the redirect target
```

```gherkin
Scenario: Gated root fails when it serves the SPA anonymously
  Given a server whose `/` answers `200` HTML
  When the same command runs
  Then the check fails with `expected redirect to /api/v1/auth/login, got 200`, so a gate that silently disappears is caught
```

## Mutation Testing Scope
- Target module: `src/platform_ci/scaffold/smoke.py (platform-ci)`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- Only a 3xx response whose `Location` starts with the configured prefix passes; every other status or location fails.

## Scope & Architectural Invariants
- Target Bounded Context: `infra` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 150
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
- Upstream-first (ADR-0017): released in platform-ci, then the 40-character SHA pin is bumped in TASK-0041.
- The default behaviour is unchanged for existing consumers (identity-service, movie-ranking-v2).

## Completion Evidence (2026-12-25)

Shipped upstream as platform-ci TASK-0033 and released as **v0.3.0** (`7617f733ba93d5972da52cc24438c7835ac32d47`). local-weather pins it via #25.

- **CLI:** `smoke-check --spa-expect-redirect <prefix>` checks the redirect without following it, and accepts 301/302/303/307/308.
- **Workflows:** `reusable-deploy-serverless.yml` and `reusable-canary.yml` have the optional `smoke-spa-expect-redirect` input.
- **For TASK-0041:** the gate redirects to `/api/v1/auth/resume`, so pass `smoke-spa-expect-redirect: /api/v1/auth/resume` in both workflows.
