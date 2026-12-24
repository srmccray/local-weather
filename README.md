# local-weather

A personal weather dashboard for **Greenbank, WA (Whidbey Island)**, planned for **[weather.stephenmccray.com](https://weather.stephenmccray.com)**. It starts with free public data (NWS, Open-Meteo, NOAA tides, ACIS/CoCoRaHS climate records) and will later take readings from a home weather station. It keeps its own long-term local record and renders it as a phone-first dashboard: Now, Next 48 h, 7-day, Coast & Sky, and History.

Governed end-to-end by **SpecOps** Project Management as Code. Built on the shared polyrepo platform:

| Dependency | Role here |
|---|---|
| [`platform-ci`](https://github.com/srmccray/platform-ci) | Dev-only CLI, git hooks, CI composite actions and reusable deploy/canary/pages workflows (SHA-pinned) |
| [`platform-cdk`](https://github.com/srmccray/platform-cdk) | CDK constructs: CloudFront + S3, HTTP API, ARM64 container Lambda, OIDC deploy roles, alarms (SHA-pinned) |
| [`identity-service`](https://github.com/srmccray/identity-service) | Google-only owner sign-in through a Stateless Cookie BFF; public weather needs no account |

## Status

Bootstrapped: specifications only. No runtime code exists yet. Start with [`TASK-0001`](docs/project/backlog/refined/0001-bootstrap-uv-workspace-fastapi-health-frontdoor-and-sha-pinn.md) and the [roadmap](docs/project/backlog/ROADMAP.md).

## Working on it (Claude Code or Antigravity)

- Agent rules: [`AGENTS.md`](AGENTS.md) (full constitution), [`CLAUDE.md`](CLAUDE.md), [`GEMINI.md`](GEMINI.md). Skills (`/curate`, `/health`, `/worker`, `spec-ops`) live in `.agents/skills/`, and `.claude/skills` links to the same files.
- Autonomous workers run through `agy` (`[execution].agent_command` in `specops.toml`).
- Until `TASK-0001` adds `pyproject.toml`, run SpecOps from the sibling checkout:
  ```bash
  uv run --project ../spec-ops spec-ops health
  uv run --project ../spec-ops spec-ops trace --verify
  ```

## Privacy

This repository and its docs site are public. The precise home location is held in SSM and git-ignored `.env` files only ([ADR-0021](docs/project/adrs/accepted/adr-0021-home-location-privacy.md)).

## Documentation

- [Data sources, features and structure research](docs/explanation/weather-data-sources-and-feature-research.md)
- [PRD registry](docs/project/product/REGISTRY.md) · [ADR registry](docs/project/adrs/REGISTRY.md) · [Priority queue](docs/project/backlog/PRIORITY.md)
