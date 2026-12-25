import { describe, expect, it } from "vitest";
import type { ForecastHour, SkyDay } from "../api/readModels";
import {
  bars,
  indexAt,
  linePath,
  linearScale,
  nextRain,
  niceDomain,
  nightIntervals,
  pathPoints,
  upcomingHours,
  whenLabel,
} from "./chart";

/** A small seeded generator, so the generative checks are repeatable. */
function rng(seed: number) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 2 ** 32;
  };
}

// 2026-12-25 07:00 PST = 15:00 UTC.
const START = Date.parse("2026-12-25T15:00:00Z");
const hour = (i: number, pct: number | null, extra: Partial<ForecastHour> = {}): ForecastHour => ({
  valid_at: new Date(START + i * 3_600_000).toISOString(),
  temperature_c: 5,
  dewpoint_c: 3,
  humidity_pct: 80,
  wind_speed_ms: 4,
  wind_gust_ms: 8,
  wind_dir_deg: 180,
  precip_probability_pct: pct,
  precip_mm: 0,
  sky_cover_pct: 90,
  ...extra,
});
const NOW = new Date(START + 60_000);
const series = (pcts: (number | null)[]) => pcts.map((p, i) => hour(i, p));

describe("scales (TASK-0018)", () => {
  it("map the domain ends to the range ends, for any domain", () => {
    const r = rng(7);
    for (let k = 0; k < 200; k++) {
      const d0 = (r() - 0.5) * 200;
      const d1 = d0 + r() * 100 + 0.001;
      const r0 = r() * 500;
      const r1 = r() * 500;
      const s = linearScale([d0, d1], [r0, r1]);
      expect(s(d0)).toBeCloseTo(r0, 6);
      expect(s(d1)).toBeCloseTo(r1, 6);
    }
    expect(linearScale([3, 3], [0, 10])(3)).toBe(5);
  });

  it.each([
    [[4.2, 9.8], 2, 5, [0, 15]],
    [[-3, 1], 0, 5, [-5, 5]],
    [[10, 10], 0, 5, [10, 15]],
    [[null, null], 2, 5, [0, 5]],
    [[0, 20], 0, 10, [0, 20]],
  ] as const)("niceDomain(%j, pad %s, step %s) = %j", (values, pad, step, out) =>
    expect(niceDomain([...values], pad, step)).toEqual(out),
  );
});

describe("paths and bars", () => {
  const x = linearScale([0, 3], [0, 30]);
  const y = linearScale([0, 10], [100, 0]);

  it("leave gaps at null hours instead of interpolating", () => {
    expect(linePath([1, 2, null, 4], x, y)).toBe("M0 90L10 80M30 60");
    expect(linePath([null, null], x, y)).toBe("");
    expect(linePath([5], x, y)).toBe("M0 50");
  });

  it("never draw a point for a null hour, for any series", () => {
    const r = rng(11);
    for (let k = 0; k < 200; k++) {
      const values = Array.from({ length: 48 }, () => (r() < 0.3 ? null : r() * 20));
      const present = values.filter((v) => v !== null).length;
      expect(pathPoints(linePath(values, x, y))).toBe(present);
      expect(bars(values, x, y, 4)).toHaveLength(present);
    }
  });

  it("build bars from zero, centred on the hour", () => {
    expect(bars([null, 5, 0], x, y, 4)).toEqual([
      { index: 1, x: 8, y: 50, width: 4, height: 50, value: 5 },
      { index: 2, x: 18, y: 100, width: 4, height: 0, value: 0 },
    ]);
  });

  it.each([
    [0, 0],
    [4, 0],
    [5, 1],
    [16, 2],
    [100, 3],
    [-10, 0],
  ])("indexAt(%s) over 0..30 with 4 hours = %s", (pos, i) =>
    expect(indexAt(pos, 0, 30, 4)).toBe(i),
  );
});

describe("night intervals", () => {
  const day = (date: string, rise: string, set: string): SkyDay => ({
    date,
    sun: {
      civil_dawn: null,
      sunrise: rise,
      solar_noon: rise,
      sunset: set,
      civil_dusk: null,
      golden_morning: null,
      golden_evening: null,
      day_length_s: null,
      day_length_change_s: null,
    },
    moon: { name: "New Moon", illumination: 0, age_days: 0 },
  });
  // Sunset 16:20 PST (00:20Z) and sunrise 07:57 PST (15:57Z).
  const days = [
    day("2026-12-25", "2026-12-25T15:57:00Z", "2026-12-26T00:20:00Z"),
    day("2026-12-26", "2026-12-26T15:57:00Z", "2026-12-27T00:20:00Z"),
  ];
  const t = (iso: string) => Date.parse(iso);

  it("run from sunset to the next sunrise, clipped to the window", () => {
    const nights = nightIntervals(days, t("2026-12-25T15:00:00Z"), t("2026-12-27T14:00:00Z"));
    expect(
      nights.map((n) => [new Date(n.start).toISOString(), new Date(n.end).toISOString()]),
    ).toEqual([
      ["2026-12-25T15:00:00.000Z", "2026-12-25T15:57:00.000Z"],
      ["2026-12-26T00:20:00.000Z", "2026-12-26T15:57:00.000Z"],
      ["2026-12-27T00:20:00.000Z", "2026-12-27T14:00:00.000Z"],
    ]);
  });

  it("are empty in daylight or without sun times", () => {
    expect(nightIntervals(days, t("2026-12-25T17:00:00Z"), t("2026-12-25T20:00:00Z"))).toEqual([]);
    expect(nightIntervals([], 0, 1)).toEqual([]);
  });
});

describe("nextRain", () => {
  it.each([
    [[10, 20, 70, 80], "Rain likely after 9 AM"],
    [[10, 49, 50], "Rain likely after 9 AM"],
    [[10, 30, 40], "Chance of rain after 8 AM"],
    [[10, 29, 49], "Chance of rain after 9 AM"],
    [[60, 70, 20], "Rain likely through 9 AM"],
    [[50, 50], "Rain likely for the next 2 hours"],
    [[0, 29, null], "No rain expected in the next 3 hours"],
  ])("%j reads %s", (pcts, text) => expect(nextRain(series(pcts), NOW)).toBe(text));

  it("says tomorrow past local midnight, and the weekday after that", () => {
    const pcts = Array.from({ length: 48 }, (_, i) => (i === 20 ? 70 : 0));
    expect(nextRain(series(pcts), NOW)).toBe("Rain likely after 3 AM tomorrow");
    expect(whenLabel("2026-12-27T23:00:00Z", NOW)).toBe("Sunday 3 PM");
    expect(whenLabel("2026-12-25T23:00:00Z", NOW)).toBe("3 PM");
  });

  it("keeps the hour containing now and at most 48", () => {
    const hours = Array.from({ length: 60 }, (_, i) => hour(i - 3, 0));
    const kept = upcomingHours(hours, NOW);
    expect(kept).toHaveLength(48);
    expect(kept[0].valid_at).toBe("2026-12-25T15:00:00.000Z");
  });
});
