import { compass, speed, type UnitSystem } from "./lib/units";

type Props = {
  dirDeg: number | null;
  speedMs: number | null;
  gustMs: number | null;
  units: UnitSystem;
};

/** An arrow pointing where the wind blows to, with speed and gust (TASK-0017). */
export function WindCompass({ dirDeg, speedMs, gustMs, units }: Props) {
  const calm = speedMs !== null && speedMs < 0.5;
  const from = compass(dirDeg);
  const label = calm
    ? "Wind calm"
    : `Wind from the ${from} at ${speed(speedMs, units)}${gustMs !== null ? `, gusting ${speed(gustMs, units)}` : ""}`;
  return (
    <figure className="wind-compass" aria-label={label} role="img">
      <svg viewBox="0 0 64 64" width="64" height="64" aria-hidden="true">
        <circle cx="32" cy="32" r="29" className="wind-ring" />
        {["N", "E", "S", "W"].map((p, i) => (
          <text
            key={p}
            x={32 + 21 * Math.sin((i * Math.PI) / 2)}
            y={36 - 21 * Math.cos((i * Math.PI) / 2)}
            className="wind-point"
          >
            {p}
          </text>
        ))}
        {!calm && dirDeg !== null && (
          // The arrow points downwind: from ``dirDeg`` towards ``dirDeg + 180``.
          <g transform={`rotate(${(dirDeg + 180) % 360} 32 32)`}>
            <path d="M32 12 L38 26 L32 22 L26 26 Z" className="wind-arrow" />
            <line x1="32" y1="22" x2="32" y2="48" className="wind-shaft" />
          </g>
        )}
      </svg>
      <figcaption>
        <span className="wind-speed">{calm ? "Calm" : `${from} ${speed(speedMs, units)}`}</span>
        {!calm && gustMs !== null && (
          <span className="wind-gust"> · gust {speed(gustMs, units)}</span>
        )}
      </figcaption>
    </figure>
  );
}
