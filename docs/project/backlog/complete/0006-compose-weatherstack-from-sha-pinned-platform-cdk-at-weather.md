---
id: 'TASK-0006'
title: "Compose WeatherStack from SHA-pinned platform-cdk at weather.stephenmccray.com"
status: Complete
created: 2026-12-24
target_bc: infra
target_release: M2
slice_type: feat
persona: "Wren"
expected_lines: 350
dependencies:
  - TASK-0001
  - TASK-0005
governing_adrs:
  - ADR-0017
  - ADR-0019
governing_prds:
  - PRD-0002
governing_stories:
  - US-0006
mutation_scope:
  - infra/lib/weather-stack.ts
prs:
- srmccray/local-weather#8
- srmccray/platform-cdk#4
---

# TASK-0006: Compose WeatherStack from SHA-pinned platform-cdk at weather.stephenmccray.com

## Summary
Create `infra/` (CDK v2 TypeScript) composing `createSiteBucket`, `createApiRepository`, `createContainerFunction`, `createEdgeRouting` (custom domain `weather.stephenmccray.com`), `ApiMonitoring`, `createScheduledInvocation` and `emitStandardOutputs`, plus `GitHubOidcRoleStack`. Wire `deploy.yml`/`canary.yml`/`deploy-pages.yml` as thin callers of platform-ci reusable workflows and follow platform-cdk's bootstrap runbook for the first image seed.

## Problem Statement & Context
Use platform-cdk defaults (no `ids` overrides; those exist only for the two migrated services). This is the first Project #3 run of platform-cdk `bootstrap-project.md` steps 3-5, so fix that page upstream if reality differs. Use `check-db-mode: daily-hour` on the canary so probes do not wake Neon; frequent probes hit `/healthz` and the static `now.json` only.

- Governing PRD: [`PRD-0002: Low-Cost Serverless Hosting at weather.stephenmccray.com`](../../product/accepted/prd-0002-low-cost-serverless-hosting-at-weather-stephenmccray-com.md)
- Governing story: [`US-0006`](../../user_stories/accepted/us-0006-compose-weatherstack-from-sha-pinned-platform-cdk.md)
- Persona: Wren

## Refinement (2026-12-24, Group E)
Facts checked on 2026-12-24:
- The account is CDK-bootstrapped (`CDKToolkit`), the GitHub OIDC provider exists, and the public `stephenmccray.com` zone has no `weather.*` records.
- platform-cdk v0.2.0 (`7f2192fc450d33fcb33156b9bb7074d35a28441f`) ships `createScheduledInvocation`.
- `reusable-deploy-serverless.yml` at the pinned platform-ci SHA (`fe40954…`) behaves as follows:
  - It runs `uv run alembic upgrade head` from the repo root, with `DATABASE_URL_UNPOOLED` or `DATABASE_URL` from SSM.
  - It smoke-tests the built image offline: `lambda_handler:handler` gets `/healthz`, with `DATABASE_URL` set to in-memory SQLite.
  - The live smoke check calls `/healthz?check_db=true` and requires `db == "ok"`.

The slice therefore also delivers:
1. **`/healthz?check_db=true`** runs `SELECT 1` through the observation store and reports `db: "ok"`, or answers `503` with `db: "error"`. A plain `/healthz` never touches the database, so frequent canary probes do not wake Neon.
2. **Neon URL normalization:** a pure `core.database_url.to_async_url` turns `postgres(ql)://…?sslmode=require&channel_binding=require` into `postgresql+asyncpg://…?ssl=require`. It is used by the store, the migrations and `scripts/`.
3. **Root `alembic.ini`** pointing at `observations:migrations`. `env.py` falls back to `DATABASE_URL` from the environment.
4. **`lambda_handler.py`:** Mangum for HTTP events. A scheduled event `{"job": "<name>"}` dispatches to `composition.jobs`, and an unknown job fails loudly.
   - The schedule (`createScheduledInvocation`, hourly, payload `{"job": "collect"}`) is created **disabled**.
   - TASK-0011 registers `collect` and enables it, so nothing runs on a schedule before the collector exists.
5. **`Dockerfile`** (Lambda Python 3.13 base pinned by digest, deps via `uv export --require-hashes`, identity-client by SHA) and `.dockerignore`, copied from movie-ranking-v2's pattern.
6. **Runtime config:** the Lambda gets `ENVIRONMENT=prod` and `SSM_PARAMETER_PREFIX=/local-weather/prod`.
   - SSM holds `DATABASE_URL`, `DATABASE_URL_UNPOOLED` (a new Neon project `local-weather` in `aws-us-east-1`), `BFF_STATE_SIGNING_KEY`, `OWNER_EMAILS` and `IDENTITY_ISSUER`/`PUBLIC_BASE_URL`.
   - Precise `HOME_*` values stay owner-supplied (ADR-0021). Until they are set, the town-level defaults apply.
7. **Bootstrap (owner-authorized on 2026-12-24):**
   - Deploy `LocalWeatherStackOidcRoles` and set the GitHub secrets and variables (`DOMAIN_NAME`, `HOSTED_ZONE_ID`, `ALERT_EMAIL`, `ENABLE_*`).
   - Do the first deploy with `-c firstDeploy=true` and push `:latest`, then hand over to CI on merge.
   - Report any gap in platform-cdk `bootstrap-project.md` upstream.

The payload-archive bucket and the static read-model publishing stay with TASK-0011 and TASK-0031. The infra mutation scope is replaced by CDK template assertions; mutmut covers the new pure Python (`core/database_url.py`).

## Definition of Done (Blackbox Frontdoor TDD)
1. Observable outcomes verified strictly through public HTTP routes, CLI commands or the browser (ADR-0003).
2. All unit, BDD (`pytest-bdd` / Playwright) and property tests pass.
3. Touched source files remain strictly under 500 lines (ADR-0002).
4. Docs in `docs/` updated for any new route, command or convention.

## Acceptance Criteria

```gherkin
Scenario: Stack synthesizes with standard outputs and the schedule
  Given `infra/` with the pinned platform-cdk SHA
  When running `npm --prefix infra test`
  Then the template contains the CloudFront alias `weather.stephenmccray.com`, one Scheduler schedule, and the standard output keys

Scenario: Live smoke check passes after first deploy
  Given the first-deploy runbook completed and `ENABLE_SMOKE_CHECK=true`
  When `deploy.yml` runs on `main`
  Then `platform-ci smoke-check --base-url https://weather.stephenmccray.com` reports `/healthz` 200
```

## Mutation Testing Scope
- Target module: `infra/lib/weather-stack.ts`
- Minimum mutation kill score: >=80% under Mutmut (ADR-0009).

## Hypothesis Invariant Properties
- CDK assertions over the synthesized template (no Hypothesis for infra).

## Scope & Architectural Invariants
- Target Bounded Context: `infra` (single bounded context)
- Estimated Implementation Diff: <400 lines
- estimated_lines: 350
- File Length Limit: all touched source files strictly <500 lines (ADR-0002).

## Completion Evidence
- PR #8 was merged at `905efe7`. `LocalWeatherStack` and `LocalWeatherStackOidcRoles` are deployed to `<account>` us-east-1 from platform-cdk v0.2.0 (`7f2192f`).
- The first deploy ran with `-c firstDeploy=true` (`CREATE_COMPLETE`, about 7 minutes), and `:latest` was then seeded into ECR.
- The first CI release (`deploy.yml` on `main`) passed every step: CDK deploy, Alembic migrations through SSM on Neon, the static sync, the image smoke test and Trivy, alias promotion, the CloudFront invalidation, and the live smoke check.
- `platform-ci smoke-check --base-url https://weather.stephenmccray.com --check-db` passes: `healthz` with `db: ok`, and the SPA's `<title>Greenbank Weather</title>`.
- `/api/v1/location` is town-level, and `?precision=exact` answers 401.
- The `local-weather-collect` schedule is deployed DISABLED until TASK-0011 registers the job.
- Two pitfalls were found and fixed here: the `*.md` asset exclude broke the README `COPY`, and zsh read `$REPO:latest` as a modifier. They went upstream as platform-cdk#4 (`bootstrap-project.md`).
- The first cold Lambda start (967 MB image) took 14.5 s; it does not affect public pages, which CloudFront serves.

