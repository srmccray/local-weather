---
id: ADR-0013
title: "Python 3.13, uv, FastAPI, Async SQLAlchemy 2 and Alembic Backend Stack"
status: Accepted
domain: "Backend"
date: '2026-12-24'
---

# ADR-0013: Python 3.13, uv, FastAPI, Async SQLAlchemy 2 and Alembic Backend Stack

## Status
Accepted

## Context
movie-ranking-v2 and identity-service run this stack in production on Lambda; reusing it keeps platform-ci archetype A, the Lambda Dockerfile pattern and agent knowledge identical across repos.

## Decision
1. Python 3.13 managed only through `uv` (`uv sync --locked`, `uv run ...`).
2. FastAPI composition root with RFC 7807 Problem Details; Pydantic v2 DTOs.
3. Async SQLAlchemy 2.0 (`NullPool` on Lambda) and Alembic migrations run by the reusable deploy.
4. `httpx` for provider clients with pooled clients and explicit timeouts.

## Consequences
- Shared patterns and fixes flow between the three services.
- Cold starts are acceptable because the dashboard is cached at the edge and offline-capable.
