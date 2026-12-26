/**
 * Count a number to its new value (TASK-0068): only when it changes after first showing, over
 * `ms` with an ease-out, and never under reduced motion. Callers keep the final value in the
 * accessible name, so screen readers hear only where it lands.
 */
import { useEffect, useRef, useState } from "react";
import { prefersReducedMotion } from "./motion";

export const easeOut = (t: number) => 1 - (1 - t) ** 3;

export function useTween(target: number | null, ms = 360): number | null {
  const [shown, setShown] = useState(target);
  const from = useRef(target);
  useEffect(() => {
    const start = from.current;
    from.current = target;
    if (target === null || start === null || start === target || prefersReducedMotion()) {
      setShown(target);
      return;
    }
    let frame = 0;
    const t0 = performance.now();
    const step = (now: number) => {
      const f = Math.min(1, (now - t0) / ms);
      setShown(start + (target - start) * easeOut(f));
      if (f < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [target, ms]);
  return shown;
}
