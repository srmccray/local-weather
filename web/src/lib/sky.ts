/**
 * The hero's living sky (TASK-0063). Pure: the sun's position through the day sets the
 * gradient, conditions tint it. Both themes are computed so CSS `light-dark()` can pick, and
 * every stop stays near its theme's card lightness so hero text keeps AA without a scrim.
 */
import type { SkyDay } from "../api/readModels";

export type Lch = [number, number, number];
export type Phase = "night" | "dawn" | "day" | "dusk";
export type Stops = { top: Lch; bottom: Lch };
export type Conditions = { cover: number | null; precip: "rain" | "snow" | null; fog: boolean };
export type Sky = { phase: Phase; light: Stops; dark: Stops };

const PALETTE: Record<"light" | "dark", Record<Phase, Stops>> = {
  light: {
    night: { top: [0.87, 0.035, 270], bottom: [0.94, 0.015, 260] },
    dawn: { top: [0.9, 0.06, 50], bottom: [0.95, 0.03, 80] },
    day: { top: [0.9, 0.045, 235], bottom: [0.96, 0.02, 220] },
    dusk: { top: [0.88, 0.065, 20], bottom: [0.94, 0.035, 60] },
  },
  dark: {
    night: { top: [0.2, 0.04, 270], bottom: [0.24, 0.03, 255] },
    dawn: { top: [0.27, 0.06, 35], bottom: [0.24, 0.035, 270] },
    day: { top: [0.29, 0.05, 240], bottom: [0.24, 0.03, 235] },
    dusk: { top: [0.27, 0.07, 330], bottom: [0.23, 0.04, 270] },
  },
};

const MIN = 60_000;
/** How long the full dawn and dusk colours hold around sunrise and sunset. */
export const GLOW_MS = 90 * MIN;

const mix = (a: number, b: number, f: number) => a + (b - a) * f;
/** Hue mixed the short way round the circle. */
function mixHue(a: number, b: number, f: number): number {
  const d = ((((b - a) % 360) + 540) % 360) - 180;
  return (((a + d * f) % 360) + 360) % 360;
}
export function mixLch(a: Lch, b: Lch, f: number): Lch {
  return [mix(a[0], b[0], f), mix(a[1], b[1], f), mixHue(a[2], b[2], f)];
}
const mixStops = (a: Stops, b: Stops, f: number): Stops => ({
  top: mixLch(a.top, b.top, f),
  bottom: mixLch(a.bottom, b.bottom, f),
});

/** The day in `days` whose civil dawn-to-dusk span is nearest `now`. */
export function dayFor(now: number, days: SkyDay[]): SkyDay | null {
  let best: SkyDay | null = null;
  let gap = Infinity;
  for (const d of days) {
    const noon = Date.parse(d.sun.solar_noon);
    const g = Math.abs(noon - now);
    if (g < gap) [best, gap] = [d, g];
  }
  return best;
}

type Key = { t: number; phase: Phase };

/** Keyframes: night at civil dawn, dawn at sunrise, day 90 min later, the mirror at dusk. */
function keyframes(day: SkyDay): Key[] | null {
  const s = day.sun;
  if (!s.civil_dawn || !s.sunrise || !s.sunset || !s.civil_dusk) return null;
  const [cd, sr, ss, ck] = [s.civil_dawn, s.sunrise, s.sunset, s.civil_dusk].map(Date.parse);
  return [
    { t: cd, phase: "night" },
    { t: sr, phase: "dawn" },
    { t: Math.min(sr + GLOW_MS, (sr + ss) / 2), phase: "day" },
    { t: Math.max(ss - GLOW_MS, (sr + ss) / 2), phase: "day" },
    { t: ss, phase: "dusk" },
    { t: ck, phase: "night" },
  ];
}

/** The untinted stops for one theme at `now`, and the nearest named phase. */
export function sunStops(
  now: number,
  day: SkyDay | null,
  theme: "light" | "dark",
): { phase: Phase; stops: Stops } {
  const keys = day ? keyframes(day) : null;
  const pal = PALETTE[theme];
  if (!keys) return { phase: "day", stops: pal.day };
  if (now <= keys[0].t || now >= keys[keys.length - 1].t)
    return { phase: "night", stops: pal.night };
  for (let i = 0; i + 1 < keys.length; i++) {
    const [a, b] = [keys[i], keys[i + 1]];
    if (a.t <= now && now <= b.t) {
      const f = b.t === a.t ? 1 : (now - a.t) / (b.t - a.t);
      const phase = f < 0.5 ? a.phase : b.phase;
      return { phase, stops: mixStops(pal[a.phase], pal[b.phase], f) };
    }
  }
  return { phase: "day", stops: pal.day };
}

/** Cloud greys the sky, rain cools and darkens it slightly, fog lifts it toward grey. */
export function tint(stop: Lch, c: Conditions, theme: "light" | "dark"): Lch {
  let [l, ch, h] = stop;
  const cover = Math.min(1, Math.max(0, (c.cover ?? 0) / 100));
  ch *= 1 - 0.75 * cover;
  if (c.precip) {
    ch *= 0.6;
    h = mixHue(h, c.precip === "snow" ? 250 : 235, 0.5);
    l += theme === "light" ? -0.03 : -0.02;
  }
  if (c.fog) {
    ch *= 0.25;
    l = mix(l, theme === "light" ? 0.92 : 0.27, 0.5);
  }
  return [l, ch, h];
}

export function skyStops(now: number, days: SkyDay[], c: Conditions): Sky {
  const day = dayFor(now, days);
  const themed = (theme: "light" | "dark") => {
    const { phase, stops } = sunStops(now, day, theme);
    return {
      phase,
      stops: { top: tint(stops.top, c, theme), bottom: tint(stops.bottom, c, theme) },
    };
  };
  const light = themed("light");
  return { phase: light.phase, light: light.stops, dark: themed("dark").stops };
}

export const oklch = ([l, c, h]: Lch) =>
  `oklch(${(l * 100).toFixed(1)}% ${c.toFixed(3)} ${h.toFixed(1)})`;

/** The CSS value for one stop in both themes. */
export const cssStop = (sky: Sky, which: "top" | "bottom") =>
  `light-dark(${oklch(sky.light[which])}, ${oklch(sky.dark[which])})`;
