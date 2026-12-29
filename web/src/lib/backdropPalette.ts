/**
 * The backdrop's own colours (TASK-0101, ADR-0032 §1). Pure.
 *
 * The hero's sky stays near the card so its text keeps AA without a scrim; that makes it
 * too faint behind the page. These stops keep a floor of difference from the page instead.
 */
import type { Lch, Sky, Stops } from "./sky";

/** The page's OKLCH lightness in each theme: mirrors `--driftwood-page` (the test checks). */
export const PAGE_L = { light: 0.972, dark: 0.17 } as const;
/**
 * The least lightness gap from the page: darker in light, lighter in dark. Dark is wider
 * because a dark card dilutes what shows through it more (TASK-0102).
 */
export const MIN_GAP = { light: 0.07, dark: 0.14 } as const;
export const CHROMA_GAIN = 1.5;
export const CHROMA_MIN = 0.03;
export const CHROMA_MAX = 0.12;

type Theme = "light" | "dark";

/** One stop kept at least its theme's `MIN_GAP` from the page, with its chroma raised and bounded. */
export function floorStop([l, c, h]: Lch, theme: Theme): Lch {
  const page = PAGE_L[theme];
  const lightness =
    theme === "light" ? Math.min(l, page - MIN_GAP.light) : Math.max(l, page + MIN_GAP.dark);
  const chroma = Math.min(CHROMA_MAX, Math.max(CHROMA_MIN, c * CHROMA_GAIN));
  return [lightness, chroma, h];
}

const floorStops = (s: Stops, theme: Theme): Stops => ({
  top: floorStop(s.top, theme),
  bottom: floorStop(s.bottom, theme),
});

/** The sky's stops, floored for the backdrop in both themes. */
export function backdropSky(sky: Sky): Sky {
  return {
    phase: sky.phase,
    light: floorStops(sky.light, "light"),
    dark: floorStops(sky.dark, "dark"),
  };
}
