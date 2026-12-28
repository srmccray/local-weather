import type { CSSProperties } from "react";
import { useEffect, useState } from "react";
import { toExtremes } from "../coast/tideCurve";
import { levelNow, normalised, wavePath } from "../coast/tideLevel";
import { usePageVisible } from "../lib/motion";
import { useReadModel } from "../useReadModel";

/** How far the wave baseline travels between the day's low and high, in vh. */
const TRAVEL_VH = 12;
const LAYERS = [
  { className: "wave wave-back", amplitude: 6 },
  { className: "wave wave-mid", amplitude: 5 },
  { className: "wave wave-front", amplitude: 4 },
];

/** Tideline (TASK-0093, ADR-0032 §5): three waves along the bottom whose baseline follows the tide. */
export function TidelineWaves() {
  const tides = useReadModel("tides.json").data;
  const visible = usePageVisible();
  const now = useMinute();
  const xs = toExtremes(tides?.extremes ?? []);
  const level = normalised(levelNow(xs, tides?.water_level?.latest ?? null, now), xs, now);
  // High water lifts the waves to the top of their travel; unknown sits mid-way.
  const shift = (1 - (level ?? 0.5)) * TRAVEL_VH;
  const style = { transform: `translateY(${shift.toFixed(2)}vh)` } as CSSProperties;
  return (
    <div
      className="ambient-backdrop"
      data-backdrop="tideline"
      data-level={level === null ? "" : level.toFixed(3)}
      data-paused={String(!visible)}
      aria-hidden="true"
    >
      <div className="tide-waves" style={style}>
        {LAYERS.map((l) => (
          <svg
            key={l.className}
            className={l.className}
            viewBox="0 0 200 40"
            preserveAspectRatio="none"
          >
            <path d={wavePath(l.amplitude, 40)} />
          </svg>
        ))}
      </div>
    </div>
  );
}

function useMinute(): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 60_000);
    return () => window.clearInterval(timer);
  }, []);
  return now;
}
