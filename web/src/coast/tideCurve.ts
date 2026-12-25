/** Pure tide-curve maths for the coast card (TASK-0021). Times are epoch milliseconds. */
import type { Alert, TideEvent } from "../api/readModels";

export type Extreme = { t: number; h: number; kind: "high" | "low"; king: boolean };

export const toExtremes = (events: TideEvent[]): Extreme[] =>
  events
    .map((e) => ({ t: Date.parse(e.time), h: e.height_m, kind: e.kind, king: e.king }))
    .sort((a, b) => a.t - b.t);

/** The extremes either side of ``t`` (``a.t <= t <= b.t``), or ``null`` outside them. */
export function bracket(t: number, xs: Extreme[]): [Extreme, Extreme] | null {
  for (let i = 0; i + 1 < xs.length; i++) {
    if (xs[i].t <= t && t <= xs[i + 1].t) return [xs[i], xs[i + 1]];
  }
  return null;
}

/** Cosine interpolation between the bracketing high and low (the harmonic approximation). */
export function heightAt(t: number, xs: Extreme[]): number | null {
  const pair = bracket(t, xs);
  if (!pair) return null;
  const [a, b] = pair;
  if (b.t === a.t) return a.h;
  const phase = (Math.PI * (t - a.t)) / (b.t - a.t);
  return (a.h + b.h) / 2 + ((a.h - b.h) / 2) * Math.cos(phase);
}

/** ``rising`` towards a high, ``falling`` towards a low; ``null`` past the last extreme. */
export function direction(t: number, xs: Extreme[]): "rising" | "falling" | null {
  const next = xs.find((x) => x.t > t);
  if (!next) return null;
  return next.kind === "high" ? "rising" : "falling";
}

export type Sample = { t: number; h: number | null };

/** The curve sampled every ``stepMs`` across ``[start, end]``; null outside the extremes. */
export function samples(xs: Extreme[], start: number, end: number, stepMs: number): Sample[] {
  const out: Sample[] = [];
  for (let t = start; t <= end; t += stepMs) out.push({ t, h: heightAt(t, xs) });
  return out;
}

/** The first active Coastal Flood alert, if any. */
export function coastalFlood(alerts: Alert[]): Alert | null {
  return alerts.find((a) => a.event.startsWith("Coastal Flood")) ?? null;
}

/** The surge worth drawing as a "with surge" curve (metres). */
export const SURGE_CURVE_M = 0.1;
