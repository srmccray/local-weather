import { describe, expect, it } from "vitest";
import { parseColor } from "./color";
import { declarations, resolve } from "./cssTokens";
import { ANCHORS, SUN_BLEND, hillColour, seasonColour, seasonSky } from "./seasons";
import { oklch } from "./sky";
import type { Sky } from "./sky";
import tokensCss from "../styles/tokens.css?raw";

const near = (a: number[], b: number[]) => a.forEach((x, i) => expect(x).toBeCloseTo(b[i], 4));

describe("US-0092 the Seasons palette", () => {
  it("is each anchor on its own day, in both themes", () => {
    near(seasonColour("2027-06-21", "light"), ANCHORS[1].light);
    near(seasonColour("2027-12-21", "dark"), ANCHORS[3].dark);
    near(seasonColour("2027-03-20", "light"), ANCHORS[0].light);
    near(seasonColour("2027-09-22", "dark"), ANCHORS[2].dark);
  });

  it("lies between autumn and winter on November 5, and wraps the year", () => {
    const [l] = seasonColour("2027-11-05", "light");
    expect(l).toBeGreaterThan(ANCHORS[2].light[0]);
    expect(l).toBeLessThan(ANCHORS[3].light[0]);
    // Jan 1 sits between Dec 21 and Mar 20: still near winter.
    const jan = seasonColour("2027-01-01", "light");
    const winter = ANCHORS[3].light;
    expect(Math.abs(jan[2] - winter[2])).toBeLessThan(Math.abs(jan[2] - ANCHORS[0].light[2]));
  });

  it("moves monotonically in lightness between summer and autumn", () => {
    const ls = ["2027-06-21", "2027-07-20", "2027-08-20", "2027-09-22"].map(
      (d) => seasonColour(d, "light")[0],
    );
    expect([...ls].sort((a, b) => b - a)).toEqual(ls);
  });

  it("leans 30% toward the sun phase", () => {
    const sun: Sky = {
      phase: "day",
      light: { top: [0.5, 0, 0], bottom: [0.5, 0, 0] },
      dark: { top: [0.2, 0, 0], bottom: [0.2, 0, 0] },
    };
    const sky = seasonSky("2027-06-21", sun);
    const expected = ANCHORS[1].light[0] * (1 - SUN_BLEND) + 0.5 * SUN_BLEND;
    expect(sky.light.top[0]).toBeCloseTo(expected, 5);
    expect(sky.phase).toBe("day");
  });

  it("matches the --season-* tokens", () => {
    const tokens = declarations(tokensCss);
    for (const a of ANCHORS) {
      for (const dark of [false, true]) {
        const [l, c, h] = dark ? a.dark : a.light;
        const css = parseColor(resolve(tokens, `--season-${a.name}`, dark));
        expect(css).toEqual(parseColor(`oklch(${l * 100}% ${c} ${h})`));
      }
    }
  });

  it("fills the hills with the season's colour in both themes", () => {
    for (const a of ANCHORS) {
      const date = `2027-${String(a.month).padStart(2, "0")}-${a.day}`;
      expect(hillColour(date)).toBe(`light-dark(${oklch(a.light)}, ${oklch(a.dark)})`);
    }
    expect(hillColour("2027-06-21")).not.toBe(hillColour("2027-12-21"));
  });
});
