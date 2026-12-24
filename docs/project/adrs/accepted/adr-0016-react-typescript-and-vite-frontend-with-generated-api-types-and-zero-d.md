---
id: ADR-0016
title: "React, TypeScript and Vite Frontend with Generated API Types and Zero-Dependency SVG Charts"
status: Accepted
domain: "Frontend"
date: '2026-12-24'
---

# ADR-0016: React, TypeScript and Vite Frontend with Generated API Types and Zero-Dependency SVG Charts

## Status
Accepted

## Context
movie-ranking-v2 built rich analytics (heatmap, radar, bell curve) with zero-dependency SVG and canvas, keeping bundles small and supply-chain risk low.

## Decision
1. React 18 + strict TypeScript + Vite; exact-pinned npm dependencies with `ignore-scripts=true`.
2. API types generated from the FastAPI OpenAPI document (`openapi-typescript`) and diff-checked in CI.
3. Charts are hand-rolled SVG with shared scale/rAF primitives; a map library is the only expected exception and needs an ADR amendment (TASK-0023).
4. Mobile-first, semantic design tokens, day/night themes, WCAG AA checked by Playwright + axe.

## Consequences
- Full control over chart accessibility and motion.
- More chart code to own (kept under file limits).
