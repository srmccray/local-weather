import type { CSSProperties } from "react";
import { useEffect, useState } from "react";
import { toExtremes } from "../coast/tideCurve";
import { hourAt } from "../coast/marine";
import { levelNow, normalised, wavePath, waveShape } from "../coast/tideLevel";
import { usePageVisible } from "../lib/motion";
import { useReadModel } from "../useReadModel";

/** How far the wave baseline travels between the day's low and high, in vh. */
const TRAVEL_VH = 12;
/** Each layer's amplitude as a multiple of the front wave's (today: 6, 5 and 4). */
const LAYERS = [
  { className: "wave wave-back", scale: 1.5 },
  { className: "wave wave-mid", scale: 1.25 },
  { className: "wave wave-front", scale: 1 },
];

/** Tideline (TASK-0093, ADR-0032 §5): three waves along the bottom whose baseline follows the tide. */
export function TidelineWaves() {
  const tides = useReadModel("tides.json").data;
  const marine = useReadModel("marine.json").data;
  const current = useReadModel("now.json").data;
  const visible = usePageVisible();
  const now = useMinute();
  const xs = toExtremes(tides?.extremes ?? []);
  const level = normalised(levelNow(xs, tides?.water_level?.latest ?? null, now), xs, now);
  // High water lifts the waves to the top of their travel; unknown sits mid-way.
  const shift = (1 - (level ?? 0.5)) * TRAVEL_VH;
  // Rough water raises the waves and wind quickens them (TASK-0104).
  const sea = hourAt(marine?.hours ?? [], now)?.wave_height_m ?? null;
  const primary = current?.primary ? current.stations[current.primary] : undefined;
  const { amplitude, driftS } = waveShape(sea, primary?.wind_speed_ms ?? null);
  const style = {
    transform: `translateY(${shift.toFixed(2)}vh)`,
    "--wave-drift": `${driftS.toFixed(1)}s`,
  } as CSSProperties;
  return (
    <div
      className="ambient-backdrop"
      data-backdrop="tideline"
      data-level={level === null ? "" : level.toFixed(3)}
      data-paused={String(!visible)}
      data-amplitude={amplitude.toFixed(2)}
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
            <path d={wavePath(amplitude * l.scale, 40)} />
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
