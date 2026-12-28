import { useMemo, useState } from "react";
import { ChartTable } from "../charts/ChartTable";
import { useUnits } from "../UnitsContext";
import { fetchWindRose } from "./api";
import { rangeOf, type View } from "./route";
import { converter } from "./units";
import { useFetch } from "./useFetch";

const SIZE = 280;
const R = 110;
const MAX_MS = 400 * 86_400_000;

/** The wedge between two angles (degrees from north) and two radii, as an SVG path. */
export function wedge(a0: number, a1: number, r0: number, r1: number, c = SIZE / 2): string {
  const p = (a: number, r: number) => {
    const t = ((a - 90) * Math.PI) / 180;
    return `${(c + r * Math.cos(t)).toFixed(1)} ${(c + r * Math.sin(t)).toFixed(1)}`;
  };
  return `M${p(a0, r0)}L${p(a0, r1)}A${r1} ${r1} 0 0 1 ${p(a1, r1)}L${p(a1, r0)}A${r0} ${r0} 0 0 0 ${p(a0, r0)}Z`;
}

/** 16 sectors of stacked speed bins for one station (TASK-0078). */
export function WindRoseView({ view, station }: { view: View; station: string | null }) {
  const { units } = useUnits();
  const [now] = useState(() => new Date());
  const full = useMemo(() => rangeOf(view.range, now, null), [view.range, now]);
  const from = new Date(Math.max(full.from.getTime(), full.to.getTime() - MAX_MS));
  const doc = useFetch(
    station && `${station}|${from.toISOString()}|${full.to.toISOString()}`,
    (signal) => fetchWindRose(station as string, from, full.to, signal),
  );
  const c = converter("m/s", units);
  if (!station) return <p>Choose a station.</p>;
  if (doc.loading && !doc.data) return <p>Loading…</p>;
  if (doc.error || !doc.data) return <p role="alert">The wind is unavailable right now.</p>;
  const rose = doc.data;
  const edges = rose.bins_ms.map((e) => Math.round(c.convert(e)));
  const binLabels = edges.map((e, i) =>
    i + 1 < edges.length ? `${e}–${edges[i + 1]} ${c.unit}` : `${e}+ ${c.unit}`,
  );
  const max = Math.max(1, ...rose.sectors.map((s) => s.hours.reduce((a, b) => a + b, 0)));
  const scale = (h: number) => 8 + (h / max) * (R - 8);
  const top = [...rose.sectors].sort(
    (a, b) => b.hours.reduce((x, y) => x + y, 0) - a.hours.reduce((x, y) => x + y, 0),
  )[0];

  return (
    <div className="explore-rose">
      <svg
        viewBox={`0 0 ${SIZE} ${SIZE}`}
        width={SIZE}
        height={SIZE}
        role="img"
        aria-label={`Wind at ${station}: ${rose.hours} hours, most often from ${top.sector}; ${rose.calm} calm and ${rose.variable} variable hours.`}
      >
        {[0.5, 1].map((f) => (
          <circle key={f} className="rose-ring" cx={SIZE / 2} cy={SIZE / 2} r={8 + f * (R - 8)} />
        ))}
        {rose.sectors.map((s) => {
          let acc = 0;
          return s.hours.map((h, b) => {
            if (h === 0) return null;
            const r0 = scale(acc);
            acc += h;
            return (
              <path
                key={`${s.sector}-${b}`}
                className="rose-wedge"
                data-bin={b}
                d={wedge(s.deg - 10, s.deg + 10, r0, scale(acc))}
              >
                <title>{`${s.sector}, ${binLabels[b]}: ${h} hours`}</title>
              </path>
            );
          });
        })}
        {["N", "E", "S", "W"].map((n, i) => {
          const t = ((i * 90 - 90) * Math.PI) / 180;
          return (
            <text
              key={n}
              className="explore-axis rose-label"
              x={SIZE / 2 + (R + 16) * Math.cos(t)}
              y={SIZE / 2 + (R + 16) * Math.sin(t) + 4}
              textAnchor="middle"
            >
              {n}
            </text>
          );
        })}
      </svg>
      <ul className="rose-legend" aria-label="Speeds">
        {binLabels.map((l, b) => (
          <li key={l}>
            <span className="rose-swatch" data-bin={b} aria-hidden="true" />
            {l}
          </li>
        ))}
      </ul>
      <p className="explore-note">
        {rose.hours} hours. Calm (under {edges[0]} {c.unit}): {rose.calm}. Variable (no direction):{" "}
        {rose.variable}.
      </p>
      <ChartTable
        caption={`Wind at ${station}, hours by direction and speed`}
        columns={["From", ...binLabels, "Total"]}
        rows={rose.sectors.map((s) => ({
          key: s.sector,
          cells: [s.sector, ...s.hours.map(String), String(s.hours.reduce((a, b) => a + b, 0))],
        }))}
      />
    </div>
  );
}
