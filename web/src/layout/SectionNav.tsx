import type { MouseEvent } from "react";
import { prefersReducedMotion } from "../lib/motion";
import { SECTIONS } from "./sections";
import { useScrollSpy } from "./useScrollSpy";

/** Sticky section chips under the header: they follow the scroll and jump on selection. */
export function SectionNav({ ready }: { ready: boolean }) {
  const [current, setCurrent] = useScrollSpy(SECTIONS, ready);

  const jump = (i: number) => (e: MouseEvent<HTMLAnchorElement>) => {
    const section = document.getElementById(SECTIONS[i].id);
    if (!section) return;
    e.preventDefault();
    setCurrent(i);
    section.scrollIntoView({
      behavior: prefersReducedMotion() ? "auto" : "smooth",
      block: "start",
    });
    const heading = document.getElementById(SECTIONS[i].heading);
    if (heading) {
      if (!heading.hasAttribute("tabindex")) heading.setAttribute("tabindex", "-1");
      heading.focus({ preventScroll: true });
    }
    history.replaceState(null, "", `#${SECTIONS[i].id}`);
  };

  return (
    <nav className="section-nav" aria-label="Sections">
      <ul>
        {SECTIONS.map((s, i) => (
          <li key={s.id}>
            <a
              href={`#${s.id}`}
              aria-current={i === current ? "true" : undefined}
              onClick={jump(i)}
            >
              {s.label}
            </a>
          </li>
        ))}
      </ul>
    </nav>
  );
}
