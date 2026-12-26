/**
 * The Sky card's geometry (TASK-0069): where the sun sits on a half-ellipse from sunrise to
 * sunset, the twilight and golden-hour segments, and the moon's lit shape. All pure.
 */
import type { SkyDay } from "../api/readModels";

export const ARC = { w: 320, h: 120, cx: 160, horizon: 100, rx: 136, ry: 84, below: 10 } as const;

export type Point = { x: number; y: number };
export type SunPhase = "before" | "day" | "after" | "unknown";

/** How far through the daylight `t` is: 0 at sunrise, 1 at sunset; outside means night. */
export function dayFraction(t: number, rise: number, set: number): number {
  return set > rise ? (t - rise) / (set - rise) : NaN;
}

/** A point on the arc for a daylight fraction, clamped to the ends. */
export function arcPoint(f: number): Point {
  const k = Math.min(1, Math.max(0, f));
  const theta = Math.PI * (1 - k);
  return { x: ARC.cx + ARC.rx * Math.cos(theta), y: ARC.horizon - ARC.ry * Math.sin(theta) };
}

/** The arc between two fractions as an SVG path, sampled finely enough to look smooth. */
export function arcSegment(from: number, to: number): string {
  const a = Math.min(1, Math.max(0, from));
  const b = Math.min(1, Math.max(0, to));
  if (!(b > a)) return "";
  const steps = Math.max(2, Math.ceil((b - a) * 48));
  const pts = Array.from({ length: steps + 1 }, (_, i) => arcPoint(a + ((b - a) * i) / steps));
  return pts.map((p, i) => `${i ? "L" : "M"}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");
}

/** A horizon x for a fraction beyond the ends, so twilight extends the horizon line. */
export function horizonX(f: number): number {
  const left = ARC.cx - ARC.rx;
  const right = ARC.cx + ARC.rx;
  const span = right - left;
  const x = f < 0 ? left + f * span : f > 1 ? right + (f - 1) * span : left + f * span;
  return Math.min(ARC.w, Math.max(0, x));
}

export type SunState = { phase: SunPhase; fraction: number; point: Point };

/** Where the sun is at `t` (ms): on the arc by day, just under the horizon at the ends by night. */
export function sunState(t: number, sun: SkyDay["sun"]): SunState {
  if (!sun.sunrise || !sun.sunset) {
    return { phase: "unknown", fraction: NaN, point: { x: ARC.cx, y: ARC.horizon + ARC.below } };
  }
  const f = dayFraction(t, Date.parse(sun.sunrise), Date.parse(sun.sunset));
  if (Number.isNaN(f)) {
    return { phase: "unknown", fraction: NaN, point: { x: ARC.cx, y: ARC.horizon + ARC.below } };
  }
  if (f < 0)
    return {
      phase: "before",
      fraction: f,
      point: { x: ARC.cx - ARC.rx, y: ARC.horizon + ARC.below },
    };
  if (f > 1)
    return {
      phase: "after",
      fraction: f,
      point: { x: ARC.cx + ARC.rx, y: ARC.horizon + ARC.below },
    };
  return { phase: "day", fraction: f, point: arcPoint(f) };
}

/** A span's fractions of the daylight, or null where the almanac has none. */
export function spanFractions(
  span: { start: string; end: string } | null,
  sun: SkyDay["sun"],
): [number, number] | null {
  if (!span || !sun.sunrise || !sun.sunset) return null;
  const rise = Date.parse(sun.sunrise);
  const set = Date.parse(sun.sunset);
  return [
    dayFraction(Date.parse(span.start), rise, set),
    dayFraction(Date.parse(span.end), rise, set),
  ];
}

/** "1 h 10 min", "25 min", "under a minute": a spoken length of time. */
export function spokenDuration(ms: number): string {
  const minutes = Math.round(Math.max(0, ms) / 60_000);
  if (minutes < 1) return "under a minute";
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  if (h === 0) return `${m} min`;
  return m === 0 ? `${h} h` : `${h} h ${m} min`;
}

/**
 * The lit part of a moon of radius `r` centred on (`c`, `c`): the right limb as a semicircle,
 * closed by an elliptical terminator of x radius `|1 - 2k| r` that bulges left past half lit.
 * Waning moons mirror it (northern hemisphere).
 */
export function moonLitPath(illumination: number, r: number, c: number): string {
  const k = Math.min(1, Math.max(0, illumination));
  const rx = Math.abs(1 - 2 * k) * r;
  const top = `${c} ${c - r}`;
  const bottom = `${c} ${c + r}`;
  return `M${top} A${r} ${r} 0 0 1 ${bottom} A${rx.toFixed(2)} ${r} 0 0 ${k > 0.5 ? 1 : 0} ${top} Z`;
}

/** The lit share of the disc that `moonLitPath` draws: half the disc plus or minus half the ellipse. */
export function moonLitShare(illumination: number): number {
  const k = Math.min(1, Math.max(0, illumination));
  const ellipse = Math.abs(1 - 2 * k);
  return k > 0.5 ? (1 + ellipse) / 2 : (1 - ellipse) / 2;
}
