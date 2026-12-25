# Architectural Spike Harness: SPIKE-0002

## Hypothesis
Static read models plus hourly batched writes keep Neon free-plan usage under 30 CU-h and 0.3 GB/month with history p95 < 1.5 s including a cold wake, and total spend under $2/month; otherwise Aurora DSQL meets the same targets.

## Timebox
4h

## Rules & Guidelines
1. Implement prototype logic strictly within `spikes/spike_0002/`.
2. Modifying files under `src/` violates write isolation and will trigger preflight rejection.
3. Run benchmark tests via `pytest spikes/spike_0002/test_spike.py`.
4. Conclude experiment via `spec-ops spike graduate SPIKE-0002 --result proven|disproven`.
