---
id: '0046'
title: "Adopt tagged first-party releases and auto-merged pin bumps"
status: Complete
prs: ["#13"]
created: 2026-12-24
target_bc: infra
allows_dependencies: true
dependencies: []
governing_adrs:
  - ADR-0025
  - ADR-0017
governing_prds:
  - PRD-0001
governing_stories:
  - US-0001
---

# TASK-0046: Adopt tagged first-party releases and auto-merged pin bumps

## Summary
Adopt platform-ci ADR-0016 per ADR-0025. `allows_dependencies: true` covers the `platform-ci` pin bump in `pyproject.toml`/`uv.lock` and the new `[tool.platform_ci.*]` keys. No third-party packages change.

Changes:
- `pyproject.toml`: `first_party_owners`, plus the `platform-ci` source pin
- `uv.lock`
- every `srmccray/platform-ci` `uses:` pin (`@ca804c4… # v0.1.0`)
- `.github/workflows/bump-pins.yml`

Out of band: enable "Allow auto-merge" in the repository settings. The App secrets are already set.

## Acceptance Criteria
```gherkin
Scenario: A first-party release arrives as a gated pin-bump PR
  Given this repository pins srmccray/platform-ci at v0.1.0 with first_party_owners = ["srmccray"] and bump-pins.yml
  When a provider dispatches first-party-release with a new tag and SHA
  Then reusable-bump-pins.yml opens platform-pins/<provider> changing only srmccray SHA pins, tag comments and lockfiles
  And `uv run platform-ci specops-guard --verify-pr` passes without a SpecOps-Task trailer
```

## Property Invariants
- Covered upstream: `bump_text` idempotence and gate-cleanliness are Hypothesis-tested in platform-ci (TASK-0029). This task adds configuration only.

## Mutation Testing Scope
- None. No domain code changes.

## Definition of Done
1. Repository preflight passes: `uv lock --check`, `uv run pytest`, `uv run platform-ci invariants --all`, `uv run platform-ci supply-chain`, `uv run platform-ci specops-guard --check-graph`.
2. Locally, `uv run platform-ci bump-pins` for a sample release yields a diff that `specops-guard --verify-pr` accepts without a trailer.
