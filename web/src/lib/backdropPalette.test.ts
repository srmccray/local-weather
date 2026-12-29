import { describe, expect, it } from "vitest";
import { parseColor } from "./color";
import { declarations, resolve } from "./cssTokens";
import { backdropSky, CHROMA_MAX, CHROMA_MIN, floorStop, MIN_GAP, PAGE_L } from "./backdropPalette";
import { seasonSky } from "./seasons";
import { skyStops, type Conditions } from "./sky";
import type { SkyDay } from "../api/readModels";
import tokensCss from "../styles/tokens.css?raw";

const DAY: SkyDay = {
  date: "2027-06-21",
  sun: {
    civil_dawn: "2027-06-21T11:30:00Z",
    sunrise: "2027-06-21T12:10:00Z",
    solar_noon: "2027-06-21T20:15:00Z",
    sunset: "2027-06-22T04:20:00Z",
    civil_dusk: "2027-06-22T05:00:00Z",
  },
} as SkyDay;

const CONDITIONS: Record<string, Conditions> = {
  clear: { cover: 0, precip: null, fog: false },
  overcast: { cover: 100, precip: null, fog: false },
  rain: { cover: 100, precip: "rain", fog: false },
  snow: { cover: 90, precip: "snow", fog: false },
  fog: { cover: 100, precip: null, fog: true },
};
// Night, dawn, day and dusk on the fixture day.
const TIMES = [
  "2027-06-21T08:00:00Z",
  "2027-06-21T12:10:00Z",
  "2027-06-21T20:15:00Z",
  "2027-06-22T04:20:00Z",
];
const SEASONS = ["2027-03-20", "2027-06-21", "2027-09-22", "2027-12-21"];

describe("US-0101 the backdrop palette", () => {
  it("keeps every stop off the page in every phase, condition, season and theme", () => {
    let checked = 0;
    for (const t of TIMES)
      for (const c of Object.values(CONDITIONS)) {
        const live = skyStops(Date.parse(t), [DAY], c);
        for (const sky of [live, ...SEASONS.map((d) => seasonSky(d, live))]) {
          const floored = backdropSky(sky);
          for (const theme of ["light", "dark"] as const)
            for (const stop of [floored[theme].top, floored[theme].bottom]) {
              expect(Math.abs(stop[0] - PAGE_L[theme])).toBeGreaterThanOrEqual(
                MIN_GAP[theme] - 1e-9,
              );
              expect(stop[1]).toBeGreaterThanOrEqual(CHROMA_MIN);
              expect(stop[1]).toBeLessThanOrEqual(CHROMA_MAX);
              checked++;
            }
        }
      }
    expect(checked).toBe(TIMES.length * 5 * 5 * 4);
  });

  it("darkens in light and lightens in dark, and keeps the hue", () => {
    expect(floorStop([0.96, 0.02, 220], "light")).toEqual([
      PAGE_L.light - MIN_GAP.light,
      0.03,
      220,
    ]);
    const [l, c, h] = floorStop([0.2, 0.04, 270], "dark");
    expect(l).toBeCloseTo(PAGE_L.dark + MIN_GAP.dark, 9);
    expect(c).toBeCloseTo(0.06, 9);
    expect(h).toBe(270);
  });

  it("leaves a stop alone that is already far from the page, bar its chroma", () => {
    expect(floorStop([0.8, 0.2, 40], "light")).toEqual([0.8, CHROMA_MAX, 40]);
  });

  it("matches the page token's lightness", () => {
    const tokens = declarations(tokensCss);
    for (const dark of [false, true]) {
      const css = parseColor(resolve(tokens, "--surface-page", dark));
      const l = dark ? PAGE_L.dark : PAGE_L.light;
      const hue = dark ? "0.025 245" : "0.007 80";
      expect(css).toEqual(parseColor(`oklch(${(l * 100).toFixed(1)}% ${hue})`));
    }
  });
});
