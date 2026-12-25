/** A moon disc lit by ``illumination``, on the right while waxing (northern hemisphere). */
export function MoonIcon({ illumination, waxing }: { illumination: number; waxing: boolean }) {
  const r = 14;
  const k = Math.min(1, Math.max(0, illumination));
  const rx = Math.abs(1 - 2 * k) * r;
  // The lit limb is a semicircle; the terminator an ellipse bulging out past half lit.
  const lit = `M16 2 A${r} ${r} 0 0 1 16 30 A${rx} ${r} 0 0 ${k > 0.5 ? 1 : 0} 16 2 Z`;
  return (
    <svg viewBox="0 0 32 32" width="40" height="40" aria-hidden="true" className="moon-icon">
      <circle cx="16" cy="16" r={r} className="moon-dark" />
      <path d={lit} className="moon-lit" transform={waxing ? undefined : "matrix(-1 0 0 1 32 0)"} />
    </svg>
  );
}
