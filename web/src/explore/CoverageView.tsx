import { useMemo, useRef, useState, type KeyboardEvent } from "react";
import { ChartTable } from "../charts/ChartTable";
import { fetchCoverage } from "./api";
import { GLYPH, WORDS, grid, problems, type Status } from "./coverage";
import { rangeOf, type View } from "./route";
import { useFetch } from "./useFetch";

const MAX_MS = 31 * 86_400_000;
const hour = new Intl.DateTimeFormat("en-US", {
  month: "short",
  day: "numeric",
  hour: "numeric",
  timeZone: "America/Los_Angeles",
});
const dayFmt = new Intl.DateTimeFormat("en-US", {
  month: "short",
  day: "numeric",
  timeZone: "America/Los_Angeles",
});
const LEGEND: Status[] = ["ok", "recovered", "late", "missed", "failed", "none"];

/** Provider by time, coloured and marked by status, with a table of the problems (TASK-0077). */
export function CoverageView({ view }: { view: View }) {
  const [now] = useState(() => new Date());
  const full = useMemo(() => rangeOf(view.range, now, null), [view.range, now]);
  const from = new Date(Math.max(full.from.getTime(), full.to.getTime() - MAX_MS));
  const clipped = from.getTime() > full.from.getTime();
  const doc = useFetch(`${from.toISOString()}|${full.to.toISOString()}`, (signal) =>
    fetchCoverage(from, full.to, signal),
  );
  const g = useMemo(() => (doc.data ? grid(doc.data) : null), [doc.data]);
  const [focus, setFocus] = useState<[number, number]>([0, 0]);
  const cells = useRef(new Map<string, HTMLSpanElement>());

  if (doc.loading && !doc.data) return <p>Loading…</p>;
  if (doc.error || !doc.data || !g) return <p role="alert">Coverage is unavailable right now.</p>;
  const label = (t: number) => (g.stepMs > 3_600_000 ? dayFmt : hour).format(new Date(t));

  const onKey = (e: KeyboardEvent<HTMLDivElement>) => {
    const [r, c] = focus;
    const moves: Record<string, [number, number]> = {
      ArrowRight: [r, Math.min(g.columns.length - 1, c + 1)],
      ArrowLeft: [r, Math.max(0, c - 1)],
      ArrowDown: [Math.min(g.rows.length - 1, r + 1), c],
      ArrowUp: [Math.max(0, r - 1), c],
      Home: [r, 0],
      End: [r, g.columns.length - 1],
    };
    const next = moves[e.key];
    if (!next) return;
    e.preventDefault();
    setFocus(next);
    cells.current.get(`${next[0]}:${next[1]}`)?.focus();
  };

  return (
    <div className="explore-coverage">
      {clipped && <p className="explore-note">Coverage shows the last 31 days of the range.</p>}
      <ul className="coverage-legend" aria-label="Legend">
        {LEGEND.map((s) => (
          <li key={s}>
            <span className="coverage-cell" data-status={s} aria-hidden="true">
              {GLYPH[s]}
            </span>
            {WORDS[s]}
          </li>
        ))}
      </ul>
      <div
        className="coverage-grid"
        role="grid"
        aria-label={`Ingestion runs by provider, one cell per ${g.stepMs > 3_600_000 ? "day" : "hour"}`}
        onKeyDown={onKey}
        style={{ ["--columns" as string]: g.columns.length }}
      >
        {g.rows.map((row, r) => (
          <div role="row" key={row.provider} className="coverage-row">
            <span role="rowheader" className="coverage-provider">
              {row.provider}
            </span>
            {row.cells.map((s, c) => (
              <span
                key={g.columns[c]}
                ref={(el) => {
                  if (el) cells.current.set(`${r}:${c}`, el);
                }}
                role="gridcell"
                className="coverage-cell"
                data-status={s}
                tabIndex={focus[0] === r && focus[1] === c ? 0 : -1}
                aria-label={`${row.provider}, ${label(g.columns[c])}: ${WORDS[s]}`}
                title={`${label(g.columns[c])}: ${WORDS[s]}`}
              >
                <span aria-hidden="true">{GLYPH[s]}</span>
              </span>
            ))}
          </div>
        ))}
      </div>
      <ChartTable
        caption="Hours that did not simply run"
        columns={["Hour", "Provider", "Status"]}
        rows={problems(doc.data).map((p) => ({
          key: `${p.provider}|${p.t}`,
          cells: [hour.format(new Date(p.t)), p.provider, WORDS[p.status]],
        }))}
      />
      {problems(doc.data).length === 0 && <p>Every run in this range succeeded on time.</p>}
    </div>
  );
}
