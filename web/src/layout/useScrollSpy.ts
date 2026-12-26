import { useEffect, useState } from "react";
import { currentSection, type Section } from "./sections";

/** Header plus section nav, in px: the line a section's top must reach to be current. */
export function stickyLine(): number {
  const nav = document.querySelector(".section-nav");
  return nav ? nav.getBoundingClientRect().bottom : 0;
}

/**
 * The index of the section in view. IntersectionObserver wakes it whenever a section crosses
 * the band under the sticky bars; the choice itself is `currentSection` over the tops.
 */
export function useScrollSpy(sections: Section[], enabled: boolean): [number, (i: number) => void] {
  const [current, setCurrent] = useState(0);
  useEffect(() => {
    if (!enabled || typeof IntersectionObserver === "undefined") return;
    const els = sections.map((s) => document.getElementById(s.id));
    if (els.some((e) => !e)) return;
    const update = () => {
      setCurrent(
        currentSection(
          els.map((e) => e!.getBoundingClientRect().top),
          stickyLine(),
          window.scrollY > 0 &&
            window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2,
        ),
      );
    };
    // Scrolling to the very end crosses no band, so a rAF-throttled scroll check covers it.
    let frame = 0;
    const onScroll = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(update);
    };
    const line = Math.round(stickyLine());
    const io = new IntersectionObserver(update, {
      rootMargin: `-${line}px 0px -50% 0px`,
      threshold: [0, 1],
    });
    els.forEach((e) => io.observe(e!));
    window.addEventListener("scrollend", update);
    window.addEventListener("scroll", onScroll, { passive: true });
    update();
    return () => {
      io.disconnect();
      window.removeEventListener("scrollend", update);
      window.removeEventListener("scroll", onScroll);
    };
  }, [sections, enabled]);
  return [current, setCurrent];
}
