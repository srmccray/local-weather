import { describe, expect, it } from "vitest";
import type { RainScore, TemperatureScore } from "../api/readModels";
import {
  best,
  biasMark,
  biasText,
  errorText,
  headline,
  pendingText,
  skillText,
  sourceName,
  sources,
} from "./rank";

const row = (over: Partial<TemperatureScore>): TemperatureScore => ({
  source: "open-meteo",
  model: "ecmwf_ifs025",
  lead_h: 24,
  mae_c: 1,
  bias_c: 0,
  n: 60,
  rank: 1,
  pending: false,
  ...over,
});

const rain = (over: Partial<RainScore>): RainScore => ({
  source: "nws",
  model: "gridpoint",
  lead_h: 24,
  brier: 0.1,
  skill: 0.2,
  n: 60,
  wet: 9,
  rank: 1,
  pending: false,
  ...over,
});

describe("US-0059 verification helpers", () => {
  it("best takes the lowest MAE at the lead, never a pending row, whatever the order", () => {
    const rows = [
      row({ model: "gfs_hrrr", mae_c: 0.9 }),
      row({ source: "nws", model: "gridpoint", mae_c: 0.4, pending: true, rank: null }),
      row({ model: "ecmwf_ifs025", mae_c: 0.6 }),
      row({ model: "best_match", mae_c: 0.1, lead_h: 48 }),
    ];
    const orders = [rows, [...rows].reverse(), [rows[2], rows[0], rows[3], rows[1]]];
    for (const order of orders) expect(best(order, 24)?.model).toBe("ecmwf_ifs025");
    expect(best(rows, 48)?.model).toBe("best_match");
    expect(best(rows, 72)).toBeNull();
    expect(best([row({ pending: true, rank: null })], 24)).toBeNull();
    expect(best([], 24)).toBeNull();
  });

  it("breaks an MAE tie by source and model, stable under order", () => {
    const a = row({ source: "nws", model: "gridpoint", mae_c: 0.5 });
    const b = row({ source: "open-meteo", model: "best_match", mae_c: 0.5 });
    expect(best([a, b], 24)).toBe(a);
    expect(best([b, a], 24)).toBe(a);
  });

  it.each([
    [0.61, "US", "1.1°F", "runs 1.1°F warm"],
    [-0.22, "US", "0.4°F", "runs 0.4°F cool"],
    [0.02, "US", "0.0°F", "no lean"],
    [-0.04, "Metric", "0.0°C", "no lean"],
    [0.6, "Metric", "0.6°C", "runs 0.6°C warm"],
    [-1.25, "Metric", "1.3°C", "runs 1.3°C cool"],
  ] as const)("%s °C in %s is %s and %s", (c, units, error, bias) => {
    expect(errorText(c, units)).toBe(error);
    expect(biasText(c, units)).toBe(bias);
  });

  it("marks bias with an arrow and words", () => {
    expect(biasMark(0.5, "US")).toEqual({ arrow: "▲", label: "runs 0.9°F warm" });
    expect(biasMark(-0.5, "Metric")).toEqual({ arrow: "▼", label: "runs 0.5°C cool" });
    expect(biasMark(0, "US")).toEqual({ arrow: "", label: "no lean" });
  });

  it("names sources and writes the headline", () => {
    expect(sourceName({ source: "nws", model: "gridpoint" })).toBe("NWS");
    expect(sourceName({ source: "open-meteo", model: "gem_hrdps_continental" })).toBe("GEM HRDPS");
    expect(sourceName({ source: "x", model: "y" })).toBe("x y");
    expect(headline([row({ mae_c: 0.61, bias_c: 0.22 })], 40, "US")).toBe(
      "Best at 24 h: ECMWF, off by 1.1°F on average (runs 0.4°F warm)",
    );
    expect(headline([row({ pending: true, rank: null })], 12, "US")).toBe(pendingText(12));
    expect(pendingText(12)).toBe("Scoring needs more data: 12 of about 90 days so far");
  });

  it.each([
    [rain({ skill: 0.18 }), "18% better than the usual chance"],
    [rain({ skill: -0.05 }), "5% worse than the usual chance"],
    [rain({ skill: 0.004 }), "no better than the usual chance"],
    [rain({ pending: true, wet: 1, rank: null }), "needs more rain (1 wet hours)"],
    [rain({ skill: null }), "needs more rain (9 wet hours)"],
  ])("rain skill %#", (r, text) => {
    expect(skillText(r)).toBe(text);
  });

  it("lists each source once, ranked at 24 h first, then by name", () => {
    const rows = [
      row({ model: "gfs_hrrr", rank: 2 }),
      row({ model: "gfs_hrrr", lead_h: 48, rank: 1 }),
      row({ source: "nws", model: "gridpoint", rank: 1 }),
      row({ model: "gem_hrdps_continental", rank: null, pending: true }),
      row({ model: "best_match", rank: null, pending: true }),
    ];
    expect(sources(rows).map(sourceName)).toEqual([
      "NWS",
      "GFS/HRRR",
      "GEM HRDPS",
      "Open-Meteo best match",
    ]);
  });
});
