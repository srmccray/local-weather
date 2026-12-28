import { describe, expect, it } from "vitest";
import type { WaterLevel } from "../api/readModels";
import { FRESH_MS, levelNow, normalised, wavePath } from "./tideLevel";
import type { Extreme } from "./tideCurve";

const H = 3_600_000;
const T0 = Date.UTC(2026, 11, 28, 12);
const xs: Extreme[] = [
  { t: T0, h: 0.4, kind: "low", king: false },
  { t: T0 + 6 * H, h: 3.2, kind: "high", king: false },
  { t: T0 + 12 * H, h: 0.6, kind: "low", king: false },
];
const obs = (minutesOld: number, m: number): WaterLevel => ({
  time: new Date(T0 + 3 * H - minutesOld * 60_000).toISOString(),
  observed_m: m,
  predicted_m: 1.8,
  surge_m: 0,
});

describe("US-0093 the Tideline level", () => {
  it("interpolates between extremes", () => {
    expect(levelNow(xs, null, T0)).toBeCloseTo(0.4, 6);
    expect(levelNow(xs, null, T0 + 6 * H)).toBeCloseTo(3.2, 6);
    expect(levelNow(xs, null, T0 + 3 * H)).toBeCloseTo(1.8, 6);
    expect(levelNow(xs, null, T0 - H)).toBeNull();
  });

  it("prefers a fresh observation, not a stale one", () => {
    expect(levelNow(xs, obs(10, 2.5), T0 + 3 * H)).toBe(2.5);
    expect(levelNow(xs, obs(FRESH_MS / 60_000, 2.5), T0 + 3 * H)).toBe(2.5);
    expect(levelNow(xs, obs(21, 2.5), T0 + 3 * H)).toBeCloseTo(1.8, 6);
  });

  it("normalises to the day's range and clamps", () => {
    const now = T0 + 6 * H;
    expect(normalised(3.2, xs, now)).toBe(1);
    expect(normalised(0.4, xs, now)).toBe(0);
    expect(normalised(1.8, xs, now)).toBeCloseTo(0.5, 6);
    expect(normalised(4.0, xs, now)).toBe(1);
    expect(normalised(-1, xs, now)).toBe(0);
    expect(normalised(null, xs, now)).toBeNull();
    expect(normalised(1, xs.slice(0, 1), T0)).toBeNull();
    // Extremes more than 13 h away do not count.
    expect(normalised(1, xs, T0 + 30 * H)).toBeNull();
  });

  it("draws a closed wave two periods wide", () => {
    const d = wavePath(5, 40);
    expect(d.startsWith("M0 5")).toBe(true);
    expect(d.endsWith("L200 40 L0 40 Z")).toBe(true);
    expect(d.match(/Q/g)).toHaveLength(8);
  });
});
