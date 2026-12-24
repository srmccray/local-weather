---
id: ADR-0017
title: "Adopt SHA-Pinned platform-ci and platform-cdk from Day One"
status: Accepted
domain: "CI/CD & Infrastructure"
date: '2026-12-24'
---

# ADR-0017: Adopt SHA-Pinned platform-ci and platform-cdk from Day One

## Status
Accepted

## Context
movie-ranking-v2 spent Milestones 17-18 migrating from local CI scripts and CDK constructs to the shared `platform-ci` and `platform-cdk`. A new service should start on them.

## Decision
1. `platform-ci` is a dev-only dependency pinned by 40-char SHA in `[tool.uv.sources]`; `platform-ci bootstrap` scaffolds workflows; hooks via `platform-ci hooks install`; config under `[tool.platform_ci.*]`.
2. `infra/package.json` pins `@srmccray/platform-cdk` as `git+https://github.com/srmccray/platform-cdk.git#<40-char-sha>` (written with `npm pkg set`), using defaults and no `ids` overrides.
3. Upstream first: missing CLI flags, workflow inputs or constructs land in those repos before this one bumps its pin.

## Consequences
- No duplicated CI or CDK code.
- Some features (scheduling) wait on an upstream release.
