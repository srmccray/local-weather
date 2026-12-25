import { describe, expect, it } from "vitest";
import type { ForecastDay } from "../api/readModels";
import { rangeBar, significance, weekScale } from "./outlook";

const fToC = (f: number) => ((f - 32) * 5) / 9;
const day = (low: number | null, high: number | null): ForecastDay => ({
  day: "2026-12-25",
  temperature_min_c: low === null ? null : fToC(low),
  temperature_max_c: high === null ? null : fToC(high),
  precip_mm: null,
  precip_probability_max_pct: null,
  day_period: null,
  night_period: null,
});

describe("week scale (TASK-0019)", () => {
  it("runs from the week's lowest low to its highest high", () => {
    const week = [day(34, 44), day(41, 52), day(38, null), day(null, 47)];
    expect(weekScale(week, "US")).toEqual({ min: 34, max: 52 });
    expect(weekScale(week, "Metric")).toEqual({ min: 1, max: 12 });
    expect(weekScale([day(null, null)], "US")).toBeNull();
    expect(weekScale([day(40, 40)], "US")).toEqual({ min: 40, max: 41 });
  });

  it("positions bars as fractions of the shared scale", () => {
    const scale = { min: 34, max: 52 };
    expect(rangeBar(fToC(34), fToC(52), scale, "US")).toEqual({ left: 0, width: 1 });
    const mid = rangeBar(fToC(43), fToC(52), scale, "US")!;
    expect(mid.left).toBeCloseTo(0.5);
    expect(mid.width).toBeCloseTo(0.5);
    // Swapped ends still draw, and values past the scale clamp.
    expect(rangeBar(fToC(52), fToC(43), scale, "US")!.left).toBeCloseTo(0.5);
    expect(rangeBar(fToC(20), fToC(60), scale, "US")).toEqual({ left: 0, width: 1 });
    expect(rangeBar(null, fToC(50), scale, "US")).toBeNull();
    expect(rangeBar(fToC(40), null, scale, "US")).toBeNull();
  });

  it.each([
    ["Coastal Flood Advisory", "advisory"],
    ["High Wind Warning", "warning"],
    ["Winter Storm Watch", "watch"],
    ["Special Weather Statement", "statement"],
    ["Flood Warning ", "warning"],
  ] as const)("%s is a %s", (event, s) => expect(significance({ event })).toBe(s));
});
