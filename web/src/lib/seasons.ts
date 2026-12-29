/** The Seasons backdrop's palette (TASK-0092, ADR-0031 §5). Pure. */
import { mixLch, oklch, type Lch, type Sky } from "./sky";

type Anchor = { month: number; day: number; light: Lch; dark: Lch; name: string };

/** Mirrored as --season-* in tokens.css; the tokens test keeps the two in step. */
export const ANCHORS: Anchor[] = [
  { name: "spring", month: 3, day: 20, light: [0.85, 0.09, 140], dark: [0.42, 0.08, 145] },
  { name: "summer", month: 6, day: 21, light: [0.88, 0.11, 85], dark: [0.48, 0.09, 80] },
  { name: "autumn", month: 9, day: 22, light: [0.78, 0.11, 45], dark: [0.42, 0.09, 40] },
  { name: "winter", month: 12, day: 21, light: [0.8, 0.03, 250], dark: [0.4, 0.04, 250] },
];

/** How far the season leans toward the sun phase's own colour. */
export const SUN_BLEND = 0.3;

const at = (year: number, a: Anchor) => Date.UTC(year, a.month - 1, a.day);

/** The season's colour on a local calendar date (`YYYY-MM-DD`), mixed between anchors. */
export function seasonColour(date: string, theme: "light" | "dark"): Lch {
  const [y, m, d] = date.split("-").map(Number);
  const t = Date.UTC(y, m - 1, d);
  // Anchors from last year's winter to next year's spring, in time order.
  const marks = [
    { t: at(y - 1, ANCHORS[3]), a: ANCHORS[3] },
    ...ANCHORS.map((a) => ({ t: at(y, a), a })),
    { t: at(y + 1, ANCHORS[0]), a: ANCHORS[0] },
  ];
  for (let i = 0; i + 1 < marks.length; i++) {
    const [p, q] = [marks[i], marks[i + 1]];
    if (p.t <= t && t <= q.t) {
      return mixLch(p.a[theme], q.a[theme], (t - p.t) / (q.t - p.t));
    }
  }
  return ANCHORS[3][theme];
}

/** The sky's stops leaned toward the season: the Seasons backdrop's auras. */
export function seasonSky(date: string, sky: Sky): Sky {
  const lean = (sun: Lch, theme: "light" | "dark") =>
    mixLch(seasonColour(date, theme), sun, SUN_BLEND);
  return {
    phase: sky.phase,
    light: { top: lean(sky.light.top, "light"), bottom: lean(sky.light.bottom, "light") },
    dark: { top: lean(sky.dark.top, "dark"), bottom: lean(sky.dark.bottom, "dark") },
  };
}

/** The Seasons hills' fill on a local date, in both themes (TASK-0103, ADR-0032 §4). */
export function hillColour(date: string): string {
  return `light-dark(${oklch(seasonColour(date, "light"))}, ${oklch(seasonColour(date, "dark"))})`;
}
