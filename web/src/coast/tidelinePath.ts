/** The header's hairline tide motif (TASK-0062): the next 24 h of tide as one SVG path. */
import type { Sample } from "./tideCurve";

export const TIDELINE_WIDTH = 1000;
export const TIDELINE_HEIGHT = 12;
/** Room for the 2 px stroke at the top and bottom. */
const PAD = 1.5;

/**
 * An SVG path across a `TIDELINE_WIDTH` × `TIDELINE_HEIGHT` box: high water at the top.
 * Gaps (null heights) start a new subpath; fewer than two known heights gives `null`.
 */
export function tidelinePath(points: Sample[]): string | null {
  const known = points.filter((p) => p.h !== null) as { t: number; h: number }[];
  if (known.length < 2 || points.length < 2) return null;
  const t0 = points[0].t;
  const span = points[points.length - 1].t - t0 || 1;
  const lo = Math.min(...known.map((p) => p.h));
  const hi = Math.max(...known.map((p) => p.h));
  const range = hi - lo || 1;
  const usable = TIDELINE_HEIGHT - 2 * PAD;
  let d = "";
  let pen = false;
  for (const p of points) {
    if (p.h === null) {
      pen = false;
      continue;
    }
    const x = ((p.t - t0) / span) * TIDELINE_WIDTH;
    const y = PAD + (hi === lo ? usable / 2 : ((hi - p.h) / range) * usable);
    d += `${pen ? "L" : "M"}${x.toFixed(1)} ${y.toFixed(2)}`;
    pen = true;
  }
  return d;
}
