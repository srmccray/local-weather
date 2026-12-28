/** Pure tide-curve maths for the coast card (TASK-0021). Times are epoch milliseconds. */
import type { Alert, TideEvent } from "../api/readModels";
import { SITE_TZ } from "../lib/time";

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

const DAY_MS = 24 * 3_600_000;
const localParts = new Intl.DateTimeFormat("en-CA", {
  timeZone: SITE_TZ,
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  hourCycle: "h23",
});
const local = (t: number) => {
  const p = Object.fromEntries(localParts.formatToParts(new Date(t)).map((x) => [x.type, x.value]));
  return { date: `${p.year}-${p.month}-${p.day}`, hour: Number(p.hour) };
};

/** The next king high within 24 h of `now` (TASK-0097), or null. */
export function kingAhead(xs: Extreme[], now: number): Extreme | null {
  return xs.find((x) => x.king && x.kind === "high" && x.t >= now && x.t - now <= DAY_MS) ?? null;
}

/**
 * When a tide falls, in words, in Greenbank's time: "tonight" between 18:00 and 06:00 (an
 * early-morning tide belongs to the night before), else "today" or "tomorrow" by local date.
 */
export function whenWord(t: number, now: number): "tonight" | "today" | "tomorrow" {
  const at = local(t);
  if (at.hour >= 18 || at.hour < 6) return "tonight";
  return at.date === local(now).date ? "today" : "tomorrow";
}
