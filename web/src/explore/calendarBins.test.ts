import { describe, expect, it } from "vitest";
import { bin, isWater, TEMP_BINS, WATER_BINS, yearDates, yearOf } from "./calendarBins";
import { switchView } from "./Explorer";
import { DEFAULT_VIEW } from "./route";
import { wedge } from "./WindRoseView";

describe("US-0078 calendar bins and the rose", () => {
  it.each([
    [0, 0, 10, false, 0],
    [10, 0, 10, false, TEMP_BINS - 1],
    [5, 0, 10, false, 3],
    [1.4, 0, 10, false, 0],
    [1.5, 0, 10, false, 1],
    [4, 4, 4, false, 3],
    [0, 0, 20, true, 0],
    [-1, 0, 20, true, 0],
    [0.1, 0, 20, true, 1],
    [5, 0, 20, true, 1],
    [5.01, 0, 20, true, 2],
    [20, 0, 20, true, WATER_BINS - 1],
    [3, 0, 0, true, 1],
  ])("bin(%d, %d, %d, water %s) is %d", (v, lo, hi, water, want) => {
    expect(bin(v, lo, hi, water)).toBe(want);
  });

  it("knows years and water", () => {
    expect(yearDates(1950)).toHaveLength(365);
    expect(yearDates(2024)).toHaveLength(366);
    expect(yearDates(2024)[59]).toBe("2024-02-29");
    expect(yearOf("7d", 2026)).toBe(2026);
    expect(yearOf({ from: "1950-01-01", to: "1950-12-31" }, 2026)).toBe(1950);
    expect(isWater("daily.precip_mm") && isWater("daily.snow_mm")).toBe(true);
    expect(isWater("daily.tmax_c")).toBe(false);
  });

  it("switches to a variable each view can draw", () => {
    const series = { ...DEFAULT_VIEW, stations: ["KPAE"] };
    expect(switchView(series, "calendar")).toMatchObject({
      view: "calendar",
      variable: "daily.tmax_c",
      stations: [],
    });
    expect(switchView(series, "wind")).toMatchObject({ view: "wind", variable: "wind_speed_ms" });
    const daily = { ...DEFAULT_VIEW, variable: "daily.precip_mm", stations: ["era5"] };
    expect(switchView(daily, "calendar")).toEqual({ ...daily, view: "calendar" });
    expect(switchView(series, "coverage")).toEqual({ ...series, view: "coverage" });
  });

  it("draws a wedge from its angles and radii", () => {
    const north = wedge(-10, 10, 10, 50, 100);
    expect(north.startsWith("M")).toBe(true);
    expect(north).toContain("A50 50 0 0 1");
    expect(north).toContain("A10 10 0 0 0");
    const [x, y] = north.slice(1).split("L")[0].split(" ").map(Number);
    expect(y).toBeLessThan(100);
    expect(Math.abs(x - 100)).toBeLessThan(2);
  });
});
