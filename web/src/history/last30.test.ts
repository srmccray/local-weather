import { describe, expect, it } from "vitest";
import type { HistoryDay } from "../api/readModels";
import { last30, last30Text, WINDOW } from "./last30";

const day = (i: number, extra: Partial<HistoryDay> = {}): HistoryDay => ({
  date: `2026-12-${String((i % 28) + 1).padStart(2, "0")}`,
  tmax_c: 10,
  tmin_c: 4,
  tmean_c: null,
  precip_mm: 2,
  gust_ms: null,
  hdd: null,
  cdd: null,
  normal_tmax_c: 9,
  normal_tmin_c: 3,
  normal_precip_mm: 3,
  anomaly_c: null,
  sources: { temperature: null, precip: null },
  ...extra,
});
const days = (n: number, extra: (i: number) => Partial<HistoryDay> = () => ({})) =>
  Array.from({ length: n }, (_, i) => day(i, extra(i)));

describe("US-0099 the last 30 days", () => {
  it("averages the anomaly and sums the rain over the last 30 days only", () => {
    // 40 days: the first 10 are far colder and drier, and must not count.
    const s = last30(days(40, (i) => (i < 10 ? { tmax_c: -20, tmin_c: -30, precip_mm: 50 } : {})));
    expect(s.anomalyC).toBeCloseTo(1, 9);
    expect(s.rainMm).toBe(2 * WINDOW);
    expect(s.normalRainMm).toBe(3 * WINDOW);
    expect(s.missing).toBe(0);
    expect(last30Text(s, "Metric")).toBe(
      "Last 30 days: +1°C vs normal · 60 mm of rain (normal 90 mm)",
    );
    expect(last30Text(s, "US")).toBe(
      "Last 30 days: +2°F vs normal · 2.4 in of rain (normal 3.5 in)",
    );
  });

  it("prefers the day's own mean, and counts missing days without hiding them", () => {
    const s = last30(
      days(30, (i) => (i < 3 ? { tmax_c: null, tmin_c: null, precip_mm: null } : { tmean_c: 8 })),
    );
    expect(s.anomalyC).toBeCloseTo(2, 9);
    expect(s.missing).toBe(3);
    expect(s.rainMm).toBe(2 * 27);
    expect(s.normalRainMm).toBe(3 * 27);
    expect(last30Text(s, "Metric")).toBe(
      "Last 30 days: +2°C vs normal · 54 mm of rain (normal 81 mm) · 3 days missing",
    );
    expect(last30Text({ ...s, missing: 1 }, "Metric")).toMatch(/· 1 day missing$/);
  });

  it("drops the rain normal when a day lacks one, and handles an empty window", () => {
    const s = last30(days(30, (i) => (i === 0 ? { normal_precip_mm: null } : {})));
    expect(s.normalRainMm).toBeNull();
    expect(last30Text(s, "Metric")).toBe("Last 30 days: +1°C vs normal · 60 mm of rain");
    const none = last30(days(30, () => ({ tmax_c: null, tmin_c: null, precip_mm: null })));
    expect(none).toEqual({ anomalyC: null, rainMm: null, normalRainMm: null, missing: 30 });
    expect(last30Text(none, "US")).toBe("Last 30 days: no records yet");
    expect(last30([])).toEqual({ anomalyC: null, rainMm: null, normalRainMm: null, missing: 0 });
  });
});
