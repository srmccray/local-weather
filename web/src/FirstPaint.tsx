import { useEffect, useState } from "react";
import { fetchReadModel, type ReadModelName } from "./api/readModels";

/**
 * What decides the first screen: the alert banner, the hero (with its nowcast line and "vs
 * normal" chip), the 48-hour card and the 7-day card's "Good day for…". A hero that grew after
 * first paint pushed the 48-hour card off a phone screen, a CLS of 0.24 on slow networks.
 */
export const FIRST_PAINT_MODELS: ReadModelName[] = [
  "now.json",
  "alerts.json",
  "hourly.json",
  "nowcast.json",
  "climate.json",
  "planner.json",
];
/** Never hold the dashboard longer than this, even if a read hangs. */
export const FIRST_PAINT_CAP_MS = 1_500;

/**
 * Whether the dashboard may show (TASK-0073). It waits until the banner and hero models have
 * settled, so a late alert never pushes the page down after first paint (CLS). The cards mount
 * hidden at the same time, and their reads share these requests (`fetchReadModel`).
 */
export function useFirstPaint(): boolean {
  const [ready, setReady] = useState(false);
  useEffect(() => {
    let live = true;
    const done = () => {
      if (live) setReady(true);
    };
    const timer = window.setTimeout(done, FIRST_PAINT_CAP_MS);
    void Promise.allSettled(FIRST_PAINT_MODELS.map((m) => fetchReadModel(m))).then(done);
    return () => {
      live = false;
      window.clearTimeout(timer);
    };
  }, []);
  return ready;
}

/** The skeleton shown in place of the cards until `useFirstPaint` is ready: no data. */
export function CardsPlaceholder() {
  return (
    <div className="shell-main dashboard dashboard-skeleton" aria-busy="true">
      <section className="hero hero-skeleton" aria-label="Loading current conditions">
        <div className="skeleton-block" />
      </section>
      {["Next 48 hours", "Next 7 days", "Tides"].map((label) => (
        <section key={label} className="card" aria-label={`Loading ${label}`}>
          <div className="skeleton-block" />
        </section>
      ))}
    </div>
  );
}
