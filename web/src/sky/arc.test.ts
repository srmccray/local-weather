import { describe, expect, it } from "vitest";
import {
  ARC,
  arcPoint,
  arcSegment,
  dayFraction,
  horizonX,
  moonLitPath,
  moonLitShare,
  spanFractions,
  spokenDuration,
  sunState,
} from "./arc";

const sun = {
  civil_dawn: "2026-12-25T15:21:00Z",
  sunrise: "2026-12-25T15:59:00Z",
  solar_noon: "2026-12-25T20:10:00Z",
  sunset: "2026-12-26T00:21:00Z",
  civil_dusk: "2026-12-26T00:57:00Z",
  golden_morning: { start: "2026-12-25T15:36:00Z", end: "2026-12-25T16:52:00Z" },
  golden_evening: { start: "2026-12-25T23:27:00Z", end: "2026-12-26T00:43:00Z" },
  day_length_s: 30120,
  day_length_change_s: 21,
};
const t = (iso: string) => Date.parse(iso);

describe("sun arc geometry (TASK-0069)", () => {
  it("runs from the left end at sunrise over the top to the right end at sunset", () => {
    expect(arcPoint(0).x).toBeCloseTo(ARC.cx - ARC.rx);
    expect(arcPoint(0).y).toBeCloseTo(ARC.horizon);
    expect(arcPoint(0.5)).toEqual({ x: ARC.cx, y: ARC.horizon - ARC.ry });
    expect(arcPoint(1).x).toBeCloseTo(ARC.cx + ARC.rx);
    expect(arcPoint(-1)).toEqual(arcPoint(0));
    expect(arcPoint(2)).toEqual(arcPoint(1));
  });

  it("rises and falls symmetrically", () => {
    for (const f of [0.1, 0.25, 0.4]) {
      expect(arcPoint(f).y).toBeCloseTo(arcPoint(1 - f).y);
      expect(arcPoint(f).y).toBeGreaterThan(arcPoint(f + 0.05).y);
    }
  });

  it.each([
    ["2026-12-25T15:59:00Z", 0, "day"],
    ["2026-12-25T18:00:00Z", 121 / 502, "day"],
    ["2026-12-26T00:21:00Z", 1, "day"],
    ["2026-12-25T14:49:00Z", -70 / 502, "before"],
    ["2026-12-26T02:00:00Z", 1 + 99 / 502, "after"],
  ])("at %s the sun is %s through the day (%s)", (iso, f, phase) => {
    const s = sunState(t(iso), sun);
    expect(s.fraction).toBeCloseTo(f, 6);
    expect(s.phase).toBe(phase);
    if (phase !== "day") expect(s.point.y).toBe(ARC.horizon + ARC.below);
  });

  it("is unknown without a sunrise or with a broken day", () => {
    expect(sunState(0, { ...sun, sunrise: null }).phase).toBe("unknown");
    expect(sunState(0, { ...sun, sunset: sun.sunrise }).phase).toBe("unknown");
    expect(dayFraction(5, 10, 10)).toBeNaN();
  });

  it("draws segments only for real spans inside the day", () => {
    expect(arcSegment(0.2, 0.2)).toBe("");
    expect(arcSegment(0.5, 0.2)).toBe("");
    expect(arcSegment(-0.5, -0.1)).toBe("");
    expect(arcSegment(0, 1).startsWith("M24.0,100.0")).toBe(true);
    expect(arcSegment(0, 1).endsWith("L296.0,100.0")).toBe(true);
    const [a, b] = spanFractions(sun.golden_morning, sun)!;
    expect(a).toBeLessThan(0);
    expect(b).toBeCloseTo(53 / 502, 6);
    expect(spanFractions(null, sun)).toBeNull();
  });

  it("extends the horizon for twilight, within the drawing", () => {
    expect(horizonX(0)).toBeCloseTo(ARC.cx - ARC.rx);
    expect(horizonX(1)).toBeCloseTo(ARC.cx + ARC.rx);
    expect(horizonX(-0.05)).toBeLessThan(horizonX(0));
    expect(horizonX(1.05)).toBeGreaterThan(horizonX(1));
    expect(horizonX(-5)).toBe(0);
    expect(horizonX(5)).toBe(ARC.w);
  });

  it.each([
    [0, "under a minute"],
    [-5, "under a minute"],
    [29_000, "under a minute"],
    [25 * 60_000, "25 min"],
    [60 * 60_000, "1 h"],
    [70 * 60_000, "1 h 10 min"],
    [381 * 60_000, "6 h 21 min"],
  ])("speaks %i ms as %s", (ms, text) => expect(spokenDuration(ms)).toBe(text));
});

describe("moon phase geometry (TASK-0069)", () => {
  it.each([0, 0.1, 0.25, 0.5, 0.75, 0.92, 1])("draws %s of the disc lit", (k) => {
    expect(moonLitShare(k)).toBeCloseTo(k, 9);
  });

  it("bulges the terminator outward past half lit", () => {
    expect(moonLitPath(0.92, 14, 16)).toBe("M16 2 A14 14 0 0 1 16 30 A11.76 14 0 0 1 16 2 Z");
    expect(moonLitPath(0.25, 14, 16)).toBe("M16 2 A14 14 0 0 1 16 30 A7.00 14 0 0 0 16 2 Z");
    expect(moonLitPath(0.5, 14, 16)).toContain("A0.00 14");
    expect(moonLitPath(2, 14, 16)).toBe(moonLitPath(1, 14, 16));
  });
});
