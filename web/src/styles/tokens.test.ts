import { describe, expect, it } from "vitest";
import { contrast, oklchToRgb, parseColor } from "../lib/color";
import tokensCss from "./tokens.css?raw";

/** The `:root` declarations, as written. */
function declarations(css: string): Map<string, string> {
  const root = /:root\s*\{([\s\S]*?)\n\}/.exec(css)![1].replace(/\/\*[\s\S]*?\*\//g, "");
  return new Map([...root.matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)].map((m) => [m[1], m[2].trim()]));
}

/** Resolve `var()` and `light-dark()` for one scheme, as the browser would. */
export function resolve(
  tokens: Map<string, string>,
  name: string,
  dark: boolean,
  depth = 0,
): string {
  if (depth > 10) throw new Error(`cycle at ${name}`);
  const raw = tokens.get(name);
  if (raw === undefined) throw new Error(`undefined token ${name}`);
  const v = /^var\((--[\w-]+)\)$/.exec(raw);
  if (v) return resolve(tokens, v[1], dark, depth + 1);
  const ld = /^light-dark\((.+)\)$/.exec(raw);
  if (ld) {
    const parts = ld[1].split(/,(?![^(]*\))/).map((s) => s.trim());
    return parts[dark ? 1 : 0];
  }
  return raw;
}

const tokens = declarations(tokensCss);
const rgb = (name: string, dark: boolean) => {
  const c = parseColor(resolve(tokens, name, dark));
  if (!c) throw new Error(`${name} is not a colour: ${resolve(tokens, name, dark)}`);
  return c;
};

const SURFACES = ["--surface-page", "--surface-card", "--surface-raised"];
/** Body text: 4.5:1 on every surface. */
const TEXT = ["--text-primary", "--text-secondary", "--accent"];
/** Coloured text in chips and banners: 4.5:1 on cards and raised surfaces. */
const SIGNAL = ["--status-ok", "--status-warn", "--status-error", "--signal-advisory"];
/** Graphics and focus: 3:1 (WCAG 1.4.11). */
const GRAPHIC = ["--water-line", "--water-3", "--evergreen-focus"];

const pairs: [string, string, number][] = [
  ...TEXT.flatMap((t) => SURFACES.map((s): [string, string, number] => [t, s, 4.5])),
  ...SIGNAL.flatMap((t) => SURFACES.slice(1).map((s): [string, string, number] => [t, s, 4.5])),
  ...GRAPHIC.flatMap((t) => SURFACES.map((s): [string, string, number] => [t, s, 3])),
  ["--surface-card", "--accent", 4.5],
];

describe("Tideline tokens (TASK-0062)", () => {
  it("converts OKLCH like the reference values", () => {
    const hex = (c: number[]) => c.map((x) => Math.round(x * 255));
    expect(hex(oklchToRgb(1, 0, 0))).toEqual([255, 255, 255]);
    expect(hex(oklchToRgb(0, 0, 0))).toEqual([0, 0, 0]);
    // oklch(62.8% 0.2577 29.23) is sRGB red.
    expect(hex(oklchToRgb(0.628, 0.2577, 29.23))).toEqual([255, 0, 0]);
    expect(parseColor("#fff")).toEqual([1, 1, 1]);
    expect(parseColor("oklch(50% 0 0)")).toEqual(parseColor("oklch(0.5 0 0)"));
    expect(parseColor("rebeccapurple")).toBeNull();
    expect(contrast([1, 1, 1], [0, 0, 0])).toBeCloseTo(21, 5);
    expect(contrast([0, 0, 0], [1, 1, 1])).toBeCloseTo(21, 5);
  });

  it("resolves every token without cycles or missing references", () => {
    for (const name of tokens.keys()) {
      expect(() => resolve(tokens, name, false)).not.toThrow();
      expect(() => resolve(tokens, name, true)).not.toThrow();
    }
  });

  for (const dark of [false, true]) {
    it.each(pairs)(`${dark ? "night" : "day"}: %s on %s is at least %s:1`, (fg, bg, min) => {
      expect(contrast(rgb(fg, dark), rgb(bg, dark))).toBeGreaterThanOrEqual(min);
    });
  }
});
