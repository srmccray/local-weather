import type { CSSProperties } from "react";
import type { Conditions, Phase } from "../lib/sky";
import { DROPS, falling, starOpacity, STARS } from "../lib/skyDetail";

/**
 * The Live sky's detail (TASK-0105, ADR-0032 §6): stars on a clear night, and rain or snow
 * while it falls. Decorative, inside the backdrop layer; the CSS animates only under
 * `prefers-reduced-motion: no-preference`, and hides the falling layer otherwise.
 */
export function SkyDetail({ phase, conditions }: { phase: Phase; conditions: Conditions }) {
  const stars = starOpacity(phase, conditions.cover);
  const kind = falling(conditions);
  return (
    <>
      {stars > 0 && (
        <svg
          className="sky-stars"
          viewBox="0 0 160 50"
          preserveAspectRatio="xMidYMid slice"
          style={{ "--star-opacity": String(stars) } as CSSProperties}
        >
          {STARS.map((s) => (
            <circle
              key={`${s.x},${s.y}`}
              className={`star star-${s.group}`}
              cx={s.x}
              cy={s.y}
              r={s.r}
            />
          ))}
        </svg>
      )}
      {kind && (
        <div className="sky-falling" data-falling={kind}>
          {DROPS.map((d) => (
            <span
              key={d.left}
              className="drop"
              style={
                { "--drop-left": `${d.left}vw`, "--drop-delay": String(d.delay) } as CSSProperties
              }
            />
          ))}
        </div>
      )}
    </>
  );
}
