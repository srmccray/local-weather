/** The Live sky's stars and falling weather (TASK-0105, ADR-0032 §6). Pure. */
import type { Conditions, Phase } from "./sky";

/** Stars show only at night under less than this much cloud. */
export const STAR_CLOUD_MAX = 50;
export const STAR_COUNT = 40;
export const DROP_COUNT = 24;

export type Star = { x: number; y: number; r: number; group: 0 | 1 | 2 };
export type Drop = { left: number; delay: number };

/** A small fixed generator, so the sky is the same on every load and in every test. */
function seeded(seed: number): () => number {
  let s = seed >>> 0;
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 2 ** 32;
  };
}

/** Star positions in a 160 × 50 box (the top half of the page), with three twinkle groups. */
export const STARS: Star[] = (() => {
  const r = seeded(48_09);
  return Array.from({ length: STAR_COUNT }, (_, i) => ({
    x: Math.round(r() * 1600) / 10,
    y: Math.round(r() * 500) / 10,
    r: 0.18 + Math.round(r() * 20) / 100,
    group: (i % 3) as 0 | 1 | 2,
  }));
})();

/** Where each drop falls from (vw) and its delay as a share of one fall. */
export const DROPS: Drop[] = (() => {
  const r = seeded(122_58);
  return Array.from({ length: DROP_COUNT }, () => ({
    left: Math.round(r() * 1000) / 10,
    delay: Math.round(r() * 100) / 100,
  }));
})();

/** How bright the stars are, 0 for none: night only, fading out as cloud nears 50 %. */
export function starOpacity(phase: Phase, cover: number | null): number {
  if (phase !== "night") return 0;
  const c = Math.min(100, Math.max(0, cover ?? 0));
  if (c >= STAR_CLOUD_MAX) return 0;
  return Math.round((0.9 * (1 - c / STAR_CLOUD_MAX) + 0.1) * 100) / 100;
}

/** What falls past the page: rain or snow while it falls, else nothing. No lightning. */
export function falling(c: Conditions): "rain" | "snow" | null {
  return c.precip;
}
