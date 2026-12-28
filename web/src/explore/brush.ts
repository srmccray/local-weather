/**
 * The overview brush (TASK-0077): a window `[a, b]` as fractions of the whole range.
 * Pointer drags and keys both go through here, so the window always stays valid.
 */
export type Window = [number, number];

export const FULL: Window = [0, 1];
/** Keyboard step: a tenth of the whole range. */
export const STEP = 0.1;

/** ``w`` inside ``[0, 1]``, at least ``min`` wide, keeping its width when it slides. */
export function clamp(w: Window, min: number): Window {
  const width = Math.min(1, Math.max(min, w[1] - w[0]));
  const a = Math.min(Math.max(w[0], 0), 1 - width);
  return [a, a + width];
}

/** Arrow keys move the window, Shift with an arrow moves its right edge, Home and End jump. */
export function keyMove(w: Window, key: string, shift: boolean, min: number): Window | null {
  const width = w[1] - w[0];
  if (key === "Home") return clamp([0, width], min);
  if (key === "End") return clamp([1 - width, 1], min);
  if (key !== "ArrowLeft" && key !== "ArrowRight") return null;
  const d = key === "ArrowRight" ? STEP : -STEP;
  if (shift) return clamp([w[0], Math.min(1, Math.max(w[0] + min, w[1] + d))], min);
  return clamp([w[0] + d, w[1] + d], min);
}

/** A drag from ``start`` to ``end`` (fractions, either order); a click selects nothing new. */
export function dragWindow(start: number, end: number, min: number): Window {
  const a = Math.min(start, end);
  const b = Math.max(start, end);
  return clamp([a, Math.max(b, a + min)], min);
}

/** The instants a window covers within ``[from, to]``. */
export function windowRange(w: Window, from: Date, to: Date): { from: Date; to: Date } {
  const span = to.getTime() - from.getTime();
  return {
    from: new Date(from.getTime() + w[0] * span),
    to: new Date(from.getTime() + w[1] * span),
  };
}
