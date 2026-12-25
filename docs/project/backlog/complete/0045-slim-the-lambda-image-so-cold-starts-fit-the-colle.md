---
id: 'TASK-0045'
title: "Slim the Lambda image so cold starts fit the collector and sign-in budgets"
status: Complete
prs: ["#14"]
created: 2026-12-25
target_bc: infra
target_release: M3
slice_type: perf
persona: "Wren"
expected_lines: 80
dependencies:
  - TASK-0006
governing_adrs:
  - ADR-0013
governing_prds:
  - PRD-0002
governing_stories:
  - US-0045
mutation_scope: []
---

# TASK-0045: Slim the Lambda image so cold starts fit the collector and sign-in budgets

## Summary
Measure, then cut the 967 MB image:
- Drop packages the Lambda base already ships (`boto3`/`botocore`, unless pinned for a reason).
- Exclude dev-only and test-only dependency groups and compiled caches.
- Pre-compile bytecode (`UV_COMPILE_BYTECODE=1`).
- Lazy-import heavy modules on the HTTP path.

Record the before and after image size and `Init Duration` from the CloudWatch `REPORT` lines in `docs/reference/hosting.md`. Target: under 3 s init at 1024 MB.

## Problem Statement & Context
The 14.5 s cold start was measured on the first request after the 2026-12-25 deploy. Once the whole site sits behind sign-in (PRD-0010), every first visit of the day starts at the Lambda, and the collector shares the same function.

- Governing PRD: [`PRD-0002`](../../product/accepted/prd-0002-low-cost-serverless-hosting-at-weather-stephenmccray-com.md)
- Governing story: [`US-0045`](../../user_stories/accepted/us-0045-slim-the-lambda-image-so-cold-starts-fit-the-colle.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands, synthesized templates or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command, secret or convention.

## Acceptance Criteria

```gherkin
Scenario: Cold start meets the budget
  Given a freshly published version
  When the first `/healthz` request is made
  Then the `REPORT` line shows `Init Duration` under 3 s, and the platform-ci container smoke check still passes
```

```gherkin
Scenario: The image carries no build tooling or duplicate SDKs
  Given the built image
  When its installed packages are listed
  Then it contains no dev-group packages and no second copy of `boto3`/`botocore`, and is at least 40% smaller than 967 MB
```

## Mutation Testing Scope
- No source module: configuration-only change.

## Hypothesis Invariant Properties
- None: no domain logic changes.

## Scope & Architectural Invariants
- Target Bounded Context: `infra` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 80
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
- Dockerfile and build only, with no application behaviour change. Keep the digest pins and `--require-hashes` installs.

## Refinement (2026-12-25, Group F)
- **Baseline:** 967 MB image and a 14.5 s first-request cold start at 512 MB (2026-12-25). Measure `Init Duration` from the CloudWatch `REPORT` line, both before and after TASK-0043's move to 1024 MB.
- **Inspect first:** `docker run --entrypoint du` over `/var/lang/lib/python3.13/site-packages`, to find the largest packages. Keep only changes that measurably help:
  - dropping duplicate `boto3`/`botocore` (the Lambda base ships them)
  - stripping `__pycache__` and tests
  - `UV_COMPILE_BYTECODE=1`
  - lazy imports on the HTTP path
- **Constraints:** keep the digest pins and `--require-hashes`. platform-ci's container `lambda_smoke` (`--default-test-env`) must still pass, along with the live smoke check.
- **Record the numbers** in `docs/reference/hosting.md`. If the image is already lean apart from unavoidable dependencies (numpy-free stack), say so and close with the measurement.

## Completion Evidence (2026-12-25)

The image now ships compiled bytecode. A read-only cold import dropped from 1.0 s to 0.29 s, and the image is 245 MB. The function runs at 1024 MB / 90 s live. The container smoke test passes on a read-only filesystem.
