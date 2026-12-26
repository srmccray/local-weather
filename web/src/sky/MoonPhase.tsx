import { moonLitPath } from "./arc";

/** The moon at its lit fraction, waxing on the right (northern hemisphere) (TASK-0069). */
export function MoonPhase({
  illumination,
  waxing,
  name,
}: {
  illumination: number;
  waxing: boolean;
  name: string;
}) {
  const r = 14;
  const pct = Math.round(Math.min(1, Math.max(0, illumination)) * 100);
  return (
    <svg
      viewBox="0 0 32 32"
      width="44"
      height="44"
      role="img"
      aria-label={`${name}, ${pct}% lit`}
      className="moon-phase"
      data-waxing={String(waxing)}
    >
      <circle cx="16" cy="16" r={r} className="moon-dark" />
      <path
        d={moonLitPath(illumination, r, 16)}
        className="moon-lit"
        transform={waxing ? undefined : "matrix(-1 0 0 1 32 0)"}
      />
      <circle cx="16" cy="16" r={r} className="moon-rim" />
    </svg>
  );
}
