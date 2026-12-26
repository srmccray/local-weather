import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { stickyLine } from "./useScrollSpy";

/** What the header pill repeats once the hero has scrolled away (TASK-0065). */
export type Snapshot = { temperature: string; description: string | null };

const Ctx = createContext<{ snap: Snapshot | null; set: (s: Snapshot | null) => void }>({
  snap: null,
  set: () => undefined,
});

export function HeroSnapshotProvider({ children }: { children: ReactNode }) {
  const [snap, set] = useState<Snapshot | null>(null);
  return <Ctx.Provider value={{ snap, set }}>{children}</Ctx.Provider>;
}

/** Called by the hero with what it shows; cleared when it unmounts. */
export function usePublishSnapshot(snap: Snapshot | null) {
  const { set } = useContext(Ctx);
  const temperature = snap?.temperature;
  const description = snap?.description;
  useEffect(() => {
    set(temperature ? { temperature, description: description ?? null } : null);
  }, [set, temperature, description]);
  useEffect(() => () => set(null), [set]);
}

/** The temperature and condition in the header, shown only while the hero is out of view. */
export function HeaderTemp() {
  const { snap } = useContext(Ctx);
  const [heroGone, setHeroGone] = useState(false);
  const showing = snap !== null;
  useEffect(() => {
    const hero = document.querySelector("#main .hero");
    if (!hero || typeof IntersectionObserver === "undefined") return;
    // The hero is gone once it is behind the sticky header and section nav.
    const header =
      stickyLine() ||
      (document.querySelector(".shell-header")?.getBoundingClientRect().height ?? 0);
    // Gone means scrolled up past the header, not merely hidden or not yet laid out.
    const io = new IntersectionObserver(
      ([e]) => {
        const rect = e.boundingClientRect;
        setHeroGone(!e.isIntersecting && rect.height > 0 && rect.bottom <= header);
      },
      {
        rootMargin: `-${Math.round(header)}px 0px 0px 0px`,
      },
    );
    io.observe(hero);
    return () => io.disconnect();
  }, [showing]);
  if (!snap) return null;
  return (
    <p className="header-temp" data-shown={heroGone ? "true" : "false"} aria-hidden={!heroGone}>
      <span className="header-temp-value">{snap.temperature}</span>
      {snap.description && <span className="header-temp-desc">{snap.description}</span>}
    </p>
  );
}
