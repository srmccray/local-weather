/** The Tideline backdrop's water level (TASK-0093, ADR-0031 §6). Pure; times in epoch ms. */
import type { WaterLevel } from "../api/readModels";
import { heightAt, type Extreme } from "./tideCurve";

/** An observation this recent beats the prediction. */
export const FRESH_MS = 20 * 60_000;
/** The "day's range": extremes within half a tidal day either side of now. */
const HALF_DAY_MS = 13 * 3_600_000;

/** The height now: a fresh observation, else cosine interpolation between extremes. */
export function levelNow(xs: Extreme[], latest: WaterLevel | null, now: number): number | null {
  if (latest && now - Date.parse(latest.time) <= FRESH_MS) return latest.observed_m;
  return heightAt(now, xs);
}

/** `level` on 0 (the day's low) to 1 (the day's high), clamped; null without a range. */
export function normalised(level: number | null, xs: Extreme[], now: number): number | null {
  if (level === null) return null;
  const near = xs.filter((x) => Math.abs(x.t - now) <= HALF_DAY_MS).map((x) => x.h);
  if (near.length < 2) return null;
  const lo = Math.min(...near);
  const hi = Math.max(...near);
  if (hi === lo) return 0.5;
  return Math.min(1, Math.max(0, (level - lo) / (hi - lo)));
}

/** One wave across a 200-unit-wide box (two periods, so a 50% shift loops seamlessly). */
export function wavePath(amplitude: number, height: number): string {
  const mid = amplitude;
  let d = `M0 ${mid}`;
  for (let x = 0; x < 200; x += 25) {
    const peak = (x / 25) % 2 === 0 ? 0 : 2 * amplitude;
    d += ` Q${x + 12.5} ${peak} ${x + 25} ${mid}`;
  }
  return `${d} L200 ${height} L0 ${height} Z`;
}
