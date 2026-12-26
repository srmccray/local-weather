import { describe, expect, it } from "vitest";
import type { SkyDay } from "../api/readModels";
import tokensCss from "../styles/tokens.css?raw";
import { contrast, oklchToRgb, parseColor } from "./color";
import { declarations, resolve } from "./cssTokens";
import { GLOW_MS, cssStop, dayFor, mixLch, skyStops, sunStops, tint, type Conditions } from "./sky";

const H = 3_600_000;
const BASE = Date.parse("2026-12-25T00:00:00Z");
// Greenbank-like winter times, in UTC.
const DAY: SkyDay = {
  date: "2026-12-25",
  sun: {
    civil_dawn: "2026-12-25T15:20:00Z",
    sunrise: "2026-12-25T15:58:00Z",
    solar_noon: "2026-12-25T20:08:00Z",
    sunset: "2026-12-26T00:18:00Z",
    civil_dusk: "2026-12-26T00:56:00Z",
    golden_morning: null,
    golden_evening: null,
    day_length_s: 30_000,
    day_length_change_s: 10,
  },
  moon: { name: "Waxing Gibbous", illumination: 0.9, age_days: 11 },
};
const at = (iso: string) => Date.parse(iso);
const CLEAR: Conditions = { cover: 0, precip: null, fog: false };

describe("living sky (TASK-0063)", () => {
  it("follows the sun through night, dawn, day, dusk and night", () => {
    const phase = (iso: string) => sunStops(at(iso), DAY, "light").phase;
    expect(phase("2026-12-25T10:00:00Z")).toBe("night");
    expect(phase("2026-12-25T15:58:00Z")).toBe("dawn");
    expect(phase("2026-12-25T20:00:00Z")).toBe("day");
    expect(phase("2026-12-26T00:18:00Z")).toBe("dusk");
    expect(phase("2026-12-26T03:00:00Z")).toBe("night");
  });

  it("holds the day colours between the glows and blends smoothly elsewhere", () => {
    const noon = sunStops(at("2026-12-25T20:00:00Z"), DAY, "light").stops;
    const later = sunStops(at("2026-12-25T21:00:00Z"), DAY, "light").stops;
    expect(noon).toEqual(later);
    // No jumps: one minute apart, no channel moves by more than a small step.
    for (let t = at(DAY.sun.civil_dawn!) - H; t < at(DAY.sun.civil_dusk!) + H; t += 60_000) {
      const a = sunStops(t, DAY, "light").stops.top;
      const b = sunStops(t + 60_000, DAY, "light").stops.top;
      expect(Math.abs(a[0] - b[0])).toBeLessThan(0.01);
      expect(Math.abs(a[1] - b[1])).toBeLessThan(0.01);
    }
    expect(GLOW_MS).toBe(90 * 60_000);
  });

  it("without solar times the sky is a plain day sky", () => {
    const polar = { ...DAY, sun: { ...DAY.sun, sunrise: null } };
    expect(sunStops(at("2026-12-25T20:00:00Z"), polar, "dark").phase).toBe("day");
    expect(sunStops(0, null, "light").phase).toBe("day");
  });

  it("picks the almanac day nearest now", () => {
    const next = {
      ...DAY,
      date: "2026-12-26",
      sun: { ...DAY.sun, solar_noon: "2026-12-26T20:08:00Z" },
    };
    expect(dayFor(at("2026-12-25T23:00:00Z"), [DAY, next])).toBe(DAY);
    expect(dayFor(at("2026-12-26T12:00:00Z"), [DAY, next])).toBe(next);
    expect(dayFor(0, [])).toBeNull();
  });

  it("cloud and fog desaturate, rain cools and darkens", () => {
    const base: [number, number, number] = [0.9, 0.06, 50];
    expect(tint(base, CLEAR, "light")).toEqual(base);
    expect(tint(base, { ...CLEAR, cover: 100 }, "light")[1]).toBeCloseTo(0.015, 5);
    const rain = tint(base, { ...CLEAR, precip: "rain" }, "light");
    expect(rain[0]).toBeLessThan(base[0]);
    expect(rain[1]).toBeLessThan(base[1]);
    expect(rain[2]).toBeGreaterThan(100);
    expect(tint(base, { ...CLEAR, fog: true }, "light")[1]).toBeLessThan(0.02);
    expect(tint(base, { ...CLEAR, cover: 250 }, "light")[1]).toBeCloseTo(0.015, 5);
  });

  it("mixes hue the short way round", () => {
    expect(mixLch([0.5, 0.1, 350], [0.5, 0.1, 10], 0.5)[2]).toBeCloseTo(0, 5);
    expect(mixLch([0.5, 0.1, 10], [0.5, 0.1, 350], 0.25)[2]).toBeCloseTo(5, 5);
  });

  it("emits light-dark() pairs that parse", () => {
    const sky = skyStops(at("2026-12-25T20:00:00Z"), [DAY], CLEAR);
    const css = cssStop(sky, "top");
    const [, light, dark] = /^light-dark\((oklch\([^)]+\)), (oklch\([^)]+\))\)$/.exec(css)!;
    expect(parseColor(light)).not.toBeNull();
    expect(parseColor(dark)).not.toBeNull();
  });

  // The scrim-free promise: every stop, at every 10 minutes of the day, in every condition,
  // keeps hero text AA in both themes.
  const tokens = declarations(tokensCss);
  const conditions: Conditions[] = [
    CLEAR,
    { cover: 100, precip: null, fog: false },
    { cover: 80, precip: "rain", fog: false },
    { cover: 90, precip: "snow", fog: false },
    { cover: null, precip: null, fog: true },
  ];
  for (const dark of [false, true]) {
    it(`${dark ? "night" : "day"} theme: hero text stays AA on every sky`, () => {
      const text = ["--text-primary", "--text-secondary", "--accent"].map((n) =>
        parseColor(resolve(tokens, n, dark))!,
      );
      let worst = 21;
      for (const c of conditions)
        for (let t = BASE; t < BASE + 48 * H; t += 10 * 60_000) {
          const sky = skyStops(t, [DAY], c);
          const stops = dark ? sky.dark : sky.light;
          for (const s of [stops.top, stops.bottom])
            for (const fg of text) worst = Math.min(worst, contrast(fg, oklchToRgb(...s)));
        }
      expect(worst).toBeGreaterThanOrEqual(4.5);
    });
  }
});
