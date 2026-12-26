/**
 * Reveal cards that arrive by scrolling (TASK-0068). Cards already on screen at first paint
 * are marked `none` and never animate, so reveals cannot delay LCP; the rest wait at `pending`
 * and turn `in` once, the first time they enter. Off entirely under reduced motion.
 */
import { useEffect } from "react";
import { prefersReducedMotion } from "./motion";

export const REVEAL_SELECTOR = ".section-grid > *";
export const STAGGER_MS = 40;

/** Each card's stagger index within its own grid, so a row arrives left to right. */
export function staggerIndex(el: Element): number {
  const parent = el.parentElement;
  return parent ? [...parent.children].indexOf(el) : 0;
}

export function useReveal(ready: boolean) {
  useEffect(() => {
    if (!ready || typeof IntersectionObserver === "undefined" || prefersReducedMotion()) return;
    const cards = [...document.querySelectorAll<HTMLElement>(REVEAL_SELECTOR)];
    const seen = new WeakSet<Element>();
    const io = new IntersectionObserver((entries) => {
      for (const e of entries) {
        const el = e.target as HTMLElement;
        if (!seen.has(el)) {
          // The first report says where the card started.
          seen.add(el);
          if (e.isIntersecting) {
            el.dataset.reveal = "none";
            io.unobserve(el);
          } else {
            el.dataset.reveal = "pending";
            el.style.setProperty("--reveal-index", String(staggerIndex(el) % 3));
          }
        } else if (e.isIntersecting) {
          el.dataset.reveal = "in";
          io.unobserve(el);
        }
      }
    });
    cards.forEach((c) => io.observe(c));
    return () => io.disconnect();
  }, [ready]);
}
