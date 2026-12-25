---
id: 'TASK-0043'
title: "Provision the raw archive bucket and the collector's AWS permissions"
status: Proposed
created: 2026-12-25
target_bc: infra
target_release: M3
slice_type: feat
persona: "Wren"
expected_lines: 160
dependencies:
  - TASK-0006
  - TASK-0032
governing_adrs:
  - ADR-0018
  - ADR-0023
  - ADR-0017
governing_prds:
  - PRD-0004
governing_stories:
  - US-0043
mutation_scope:
  - infra/lib/weather-stack.ts
---

# TASK-0043: Provision the raw archive bucket and the collector's AWS permissions

## Summary
Add a private raw-archive bucket to `WeatherStack`: block public access, SSE-S3, TLS-only, `RETAIN` on delete, and a lifecycle rule moving `raw/` to Glacier Instant Retrieval after 90 days (ADR-0018 §2). Set `ARCHIVE_URL=s3://<bucket>/raw` on the function.

Grant the function role exactly:
- `s3:PutObject`, `GetObject` and `ListBucket` on the archive.
- `s3:PutObject` on `data/*` in the site bucket.
- `cloudfront:CreateInvalidation` on the distribution.

Raise the function timeout from 30 s to 90 s. The HTTP API still caps request handling at 30 s; only scheduled jobs gain the headroom. Memory goes from 512 MB to 1024 MB, which also speeds cold starts.

## Problem Statement & Context
Found on 2026-12-25 while detailing the pipeline. The deployed function has none of this:
- `ARCHIVE_URL` defaults to `file://.local/archive`. Lambda's filesystem is read-only outside `/tmp`, so TASK-0011's first archived fetch would fail.
- There is no S3 or CloudFront grant for publishing read models (TASK-0031).
- A cold start (14.5 s measured) plus a full collection run can exceed 30 s.

A plain `aws-cdk-lib` bucket in the consumer stack is fine. If platform-cdk gains an archive-bucket construct, adopt it instead (ADR-0017).

- Governing PRD: [`PRD-0004`](../../product/accepted/prd-0004-public-weather-data-accumulation.md)
- Governing story: [`US-0043`](../../user_stories/accepted/us-0043-provision-the-raw-archive-bucket-and-the-collector.md)
- Persona: Wren

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands, synthesized templates or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command, secret or convention.

## Acceptance Criteria

```gherkin
Scenario: Collector writes the raw payload to the archive bucket
  Given the synthesized `WeatherStack`
  When the template is inspected
  Then the function has `ARCHIVE_URL` pointing at the new bucket and a policy allowing put, get and list there, and the bucket blocks public access and enforces TLS
```

```gherkin
Scenario: Archived payloads move to Glacier Instant Retrieval after 90 days
  Given the archive bucket
  When its lifecycle configuration is inspected
  Then objects under `raw/` transition to `GLACIER_IR` after 90 days and are never expired
```

```gherkin
Scenario: Collector can publish read models but nothing else in the site bucket
  Given the function role policy
  When it is inspected
  Then it allows `s3:PutObject` only on `data/*` in the site bucket and `cloudfront:CreateInvalidation` only on this distribution, with no wildcard resources
```

## Mutation Testing Scope
- Target module: `infra/lib/weather-stack.ts`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- The CDK test asserts no statement in the function policy has `Resource: *` apart from the X-Ray and CloudWatch entries the construct already adds.

## Scope & Architectural Invariants
- Target Bounded Context: `infra` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 160
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).
- Land this first in the collection group: TASK-0011, TASK-0031 and TASK-0032's live path depend on it.
- The bucket name and ARN come from stack outputs and are never committed.
