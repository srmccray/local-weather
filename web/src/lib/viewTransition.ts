/** Cross-fade a whole-page change (theme, units) where supported and motion is welcome. */
import { flushSync } from "react-dom";
import { prefersReducedMotion } from "./motion";

type WithTransition = Document & { startViewTransition?: (cb: () => void) => unknown };

export function withViewTransition(update: () => void): void {
  const doc = document as WithTransition;
  if (typeof doc.startViewTransition !== "function" || prefersReducedMotion()) {
    update();
    return;
  }
  doc.startViewTransition(() => flushSync(update));
}
