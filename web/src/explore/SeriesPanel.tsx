import { useState, type KeyboardEvent, type PointerEvent } from "react";
import { linearScale, niceDomain } from "../lib/chart";
import { nearest, pick, type Line } from "./seriesData";
import { timeTicks } from "./timeScale";
import { format, type Converter } from "./units";

export const PANEL_H = 160;
const LEFT = 48;
const RIGHT_PAD = 60;
const TOP = 10;
const BOTTOM = PANEL_H - 22;
export const DASHES = ["", "6 3", "2 3", "8 3 2 3"];

const when = new Intl.DateTimeFormat("en-US", {
  month: "short",
  day: "numeric",
  hour: "numeric",
  minute: "2-digit",
  timeZone: "America/Los_Angeles",
});

/** One variable's panel: per station a min/max band and the mean line (TASK-0077). */
export function SeriesPanel({
  label,
  lines,
  from,
  to,
  width,
  c,
  onPick,
}: {
  label: string;
  lines: Line[];
  from: Date;
  to: Date;
  width: number;
  c: Converter;
  /** Opens the stored record behind a raw point (TASK-0079). */
  onPick?: (p: { station: string; t: number }) => void;
}) {
  const [cursor, setCursor] = useState<number | null>(null);
  const right = Math.max(LEFT + 40, width - RIGHT_PAD);
  const x = linearScale([from.getTime(), to.getTime()], [LEFT, right]);
  const values = lines.flatMap((l) => l.samples.flatMap((s) => [c.convert(s.lo), c.convert(s.hi)]));
  const span = values.length ? Math.max(...values) - Math.min(...values) : 1;
  const step = span > 50 ? 10 : span > 10 ? 5 : span > 2 ? 1 : 0.5;
  const domain = niceDomain(values, step / 2, step);
  const y = linearScale(domain, [BOTTOM, TOP]);
  const yTicks: number[] = [];
  for (
    let v = domain[0];
    v <= domain[1] + 1e-9;
    v += step * Math.ceil((domain[1] - domain[0]) / step / 4)
  ) {
    yTicks.push(v);
  }
  const ticks = timeTicks(from, to, Math.max(2, Math.floor((right - LEFT) / 90)));
  const all = lines.flatMap((l) => l.samples.map((s) => s.t)).sort((a, b) => a - b);

  const readout =
    cursor === null
      ? null
      : lines
          .map((l) => {
            const s = nearest(l.samples, cursor);
            if (!s) return `${l.station}: no data`;
            const range = s.lo === s.hi ? "" : ` (${format(s.lo, c)} to ${format(s.hi, c)})`;
            return `${l.station} ${format(s.mean, c)}${range}`;
          })
          .join(" · ");

  const onPointer = (e: PointerEvent<SVGSVGElement>) => {
    const box = e.currentTarget.getBoundingClientRect();
    const px = ((e.clientX - box.left) / box.width) * width;
    const frac = Math.min(1, Math.max(0, (px - LEFT) / (right - LEFT)));
    setCursor(from.getTime() + frac * (to.getTime() - from.getTime()));
  };
  const pickable = Boolean(onPick) && lines.some((l) => l.raw && l.samples.length > 0);
  const open = (t: number | null) => {
    const p = t === null ? null : pick(lines, t);
    if (p && onPick) onPick(p);
  };
  const onKey = (e: KeyboardEvent<SVGSVGElement>) => {
    if (e.key === "Enter" && pickable) {
      e.preventDefault();
      open(cursor);
      return;
    }
    if (all.length === 0 || (e.key !== "ArrowLeft" && e.key !== "ArrowRight")) return;
    e.preventDefault();
    const i = cursor === null ? -1 : all.findIndex((t) => t >= cursor);
    const next = e.key === "ArrowRight" ? Math.min(all.length - 1, i + 1) : Math.max(0, i - 1);
    setCursor(all[next]);
  };

  return (
    <figure className="explore-panel">
      <figcaption className="explore-panel-head">
        <span className="explore-panel-label">
          {label} ({c.unit})
        </span>
        <span className="explore-readout" aria-live="polite">
          {readout && cursor !== null ? `${when.format(new Date(cursor))}: ${readout}` : ""}
        </span>
      </figcaption>
      <svg
        viewBox={`0 0 ${width} ${PANEL_H}`}
        width={width}
        height={PANEL_H}
        role="img"
        tabIndex={0}
        aria-label={`${label} for ${lines.map((l) => l.station).join(", ")}. Arrow keys read values.${
          pickable ? " Enter opens the stored record." : ""
        }`}
        data-pickable={pickable || undefined}
        onClick={pickable ? () => open(cursor) : undefined}
        onPointerMove={onPointer}
        onPointerLeave={() => setCursor(null)}
        onKeyDown={onKey}
        onBlur={() => setCursor(null)}
      >
        {yTicks.map((v) => (
          <g key={v} className="explore-grid">
            <line x1={LEFT} x2={right} y1={y(v)} y2={y(v)} />
            <text x={LEFT - 6} y={y(v) + 4} textAnchor="end">
              {Number(v.toFixed(2))}
            </text>
          </g>
        ))}
        {ticks.map((t) => (
          <text
            key={t.t.getTime()}
            className="explore-axis"
            x={x(t.t.getTime())}
            y={PANEL_H - 6}
            textAnchor="middle"
          >
            {t.label}
          </text>
        ))}
        {lines.map((l, i) => {
          const pts = l.samples;
          if (pts.length === 0) return null;
          const band =
            pts.map((s) => `${x(s.t).toFixed(1)},${y(c.convert(s.hi)).toFixed(1)}`).join(" ") +
            " " +
            [...pts]
              .reverse()
              .map((s) => `${x(s.t).toFixed(1)},${y(c.convert(s.lo)).toFixed(1)}`)
              .join(" ");
          const mean = pts
            .map(
              (s, j) => `${j ? "L" : "M"}${x(s.t).toFixed(1)} ${y(c.convert(s.mean)).toFixed(1)}`,
            )
            .join("");
          const last = pts[pts.length - 1];
          return (
            <g key={l.station} className={`explore-line station-${i}`} data-station={l.station}>
              <polygon className="explore-band" points={band} />
              <path className="explore-mean" d={mean} strokeDasharray={DASHES[i] || undefined} />
              <text className="explore-end" x={x(last.t) + 4} y={y(c.convert(last.mean)) + 4}>
                {l.station}
              </text>
            </g>
          );
        })}
        {cursor !== null && (
          <line className="explore-cursor" x1={x(cursor)} x2={x(cursor)} y1={TOP} y2={BOTTOM} />
        )}
      </svg>
    </figure>
  );
}
