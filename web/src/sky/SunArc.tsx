import { useEffect, useRef, useState } from "react";
import type { SkyDay } from "../api/readModels";
import { clockTime } from "../lib/time";
import { useTween } from "../lib/useTween";
import {
  ARC,
  arcPoint,
  arcSegment,
  horizonX,
  spanFractions,
  spokenDuration,
  sunState,
} from "./arc";

/** What the arc says in words: where the sun is and what it does next. */
export function sunLabel(now: number, sun: SkyDay["sun"], tomorrow?: SkyDay["sun"]): string {
  const s = sunState(now, sun);
  if (s.phase === "unknown") return "No sunrise or sunset today";
  if (s.phase === "before") {
    return `Sun rises in ${spokenDuration(Date.parse(sun.sunrise!) - now)}, at ${clockTime(sun.sunrise)}`;
  }
  if (s.phase === "after") {
    return tomorrow?.sunrise
      ? `Sun set at ${clockTime(sun.sunset)}; rises ${clockTime(tomorrow.sunrise)} tomorrow`
      : `Sun set at ${clockTime(sun.sunset)}`;
  }
  return (
    `Sun ${Math.round(s.fraction * 100)}% through the day; ` +
    `sets ${clockTime(sun.sunset)}, in ${spokenDuration(Date.parse(sun.sunset!) - now)}`
  );
}

/** Ease from the sunrise end to the sun's place once, the first time the arc is on screen. */
function useFirstView(fraction: number) {
  const ref = useRef<SVGSVGElement>(null);
  const [seen, setSeen] = useState(typeof IntersectionObserver === "undefined");
  useEffect(() => {
    const el = ref.current;
    if (seen || !el) return;
    const io = new IntersectionObserver(([e]) => e.isIntersecting && setSeen(true));
    io.observe(el);
    return () => io.disconnect();
  }, [seen]);
  const shown = useTween(seen ? fraction : 0, 900);
  return [ref, shown ?? fraction] as const;
}

/** Today's sun arc from `almanac.json`: daylight, twilight ends and golden hours (TASK-0069). */
export function SunArc({ day, tomorrow, now }: { day: SkyDay; tomorrow?: SkyDay; now: number }) {
  const { sun } = day;
  const state = sunState(now, sun);
  const onArc = state.phase === "day";
  const [ref, shown] = useFirstView(onArc ? state.fraction : 0);
  const sunAt = onArc ? arcPoint(shown) : state.point;
  const label = sunLabel(now, sun, tomorrow?.sun);
  const dawn = spanFractions(
    sun.civil_dawn && sun.sunrise ? { start: sun.civil_dawn, end: sun.sunrise } : null,
    sun,
  );
  const dusk = spanFractions(
    sun.sunset && sun.civil_dusk ? { start: sun.sunset, end: sun.civil_dusk } : null,
    sun,
  );
  const golden = [spanFractions(sun.golden_morning, sun), spanFractions(sun.golden_evening, sun)];
  return (
    <svg
      ref={ref}
      viewBox={`0 0 ${ARC.w} ${ARC.h}`}
      className="sun-arc"
      role="img"
      aria-label={label}
      data-phase={state.phase}
      data-fraction={Number.isFinite(state.fraction) ? state.fraction.toFixed(3) : ""}
    >
      <line className="sun-horizon" x1={0} x2={ARC.w} y1={ARC.horizon} y2={ARC.horizon} />
      {dawn && (
        <line
          className="sun-twilight sun-twilight-dawn"
          x1={horizonX(dawn[0])}
          x2={horizonX(0)}
          y1={ARC.horizon}
          y2={ARC.horizon}
        />
      )}
      {dusk && (
        <line
          className="sun-twilight sun-twilight-dusk"
          x1={horizonX(1)}
          x2={horizonX(dusk[1])}
          y1={ARC.horizon}
          y2={ARC.horizon}
        />
      )}
      <path className="sun-path" d={arcSegment(0, 1)} />
      {onArc && <path className="sun-travelled" d={arcSegment(0, shown)} />}
      {golden.map((g, i) =>
        g ? (
          <path
            key={i}
            className="sun-golden"
            data-golden={i ? "evening" : "morning"}
            d={arcSegment(g[0], g[1])}
          />
        ) : null,
      )}
      <circle
        className="sun-disc"
        cx={sunAt.x.toFixed(1)}
        cy={sunAt.y.toFixed(1)}
        r={onArc ? 7 : 5}
        data-below={onArc ? undefined : "true"}
      />
      <text className="sun-end" x={ARC.cx - ARC.rx} y={ARC.h - 2}>
        {clockTime(sun.sunrise)}
      </text>
      <text className="sun-end" x={ARC.cx + ARC.rx} y={ARC.h - 2}>
        {clockTime(sun.sunset)}
      </text>
    </svg>
  );
}
