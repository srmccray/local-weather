import { useCallback, useMemo, useState } from "react";
import { ChartTable } from "../charts/ChartTable";
import { useUnits } from "../UnitsContext";
import { downloadExport, exportHref, fetchSeries } from "./api";
import { FULL, windowRange } from "./brush";
import { Overview } from "./Overview";
import { RecordSheet } from "./RecordSheet";
import { rangeOf, type View } from "./route";
import { lines, times } from "./seriesData";
import { SeriesPanel } from "./SeriesPanel";
import { converter, format } from "./units";
import { useFetch, useWidth } from "./useFetch";
import { variable as variableOf } from "./variables";

const OVERVIEW_BUCKETS = 200;
const rowTime = new Intl.DateTimeFormat("en-US", {
  year: "numeric",
  month: "short",
  day: "numeric",
  hour: "numeric",
  minute: "2-digit",
  timeZone: "America/Los_Angeles",
});

/** Overview with brush, the panel for the brushed window, and its table (TASK-0077). */
export function SeriesView({
  view,
  stations,
  earliest,
  onView,
}: {
  view: View;
  stations: string[];
  earliest: Date | null;
  onView: (v: View) => void;
}) {
  const { units } = useUnits();
  const [now] = useState(() => new Date());
  const [box, setBox] = useState<HTMLDivElement | null>(null);
  const [picked, setPicked] = useState<{ station: string; t: number } | null>(null);
  const closeRecord = useCallback(() => setPicked(null), []);
  const width = useWidth(box);
  const full = useMemo(() => rangeOf(view.range, now, earliest), [view.range, now, earliest]);
  const w = view.brush ?? FULL;
  const shown = windowRange(w, full.from, full.to);
  const buckets = Math.max(50, Math.min(1000, width - 108));
  const base = stations.length ? `${view.variable}|${stations.join(",")}` : null;
  const overview = useFetch(
    base && `${base}|${full.from.toISOString()}|${full.to.toISOString()}`,
    (signal) =>
      fetchSeries(
        { variable: view.variable, stations, ...full, buckets: OVERVIEW_BUCKETS },
        signal,
      ),
  );
  const detail = useFetch(
    base && `${base}|${shown.from.toISOString()}|${shown.to.toISOString()}|${buckets}`,
    (signal) => fetchSeries({ variable: view.variable, stations, ...shown, buckets }, signal),
  );
  const label = variableOf(view.variable).label;
  const c = converter(detail.data?.unit ?? overview.data?.unit ?? "", units);
  const detailLines = detail.data ? lines(detail.data) : [];
  const rows = times(detailLines).map((t) => ({
    key: String(t),
    cells: [
      rowTime.format(new Date(t)),
      ...detailLines.map((l) => {
        const s = l.samples.find((x) => x.t === t);
        if (!s) return "—";
        return s.lo === s.hi
          ? format(s.mean, c)
          : `${format(s.mean, c)} (${format(s.lo, c)} to ${format(s.hi, c)})`;
      }),
    ],
  }));

  if (!base) return null;
  return (
    <div className="explore-series" ref={setBox}>
      {overview.data && (
        <Overview
          lines={lines(overview.data)}
          from={full.from}
          to={full.to}
          width={width}
          window={w}
          onWindow={(next) =>
            onView({ ...view, brush: next[0] === 0 && next[1] === 1 ? null : next })
          }
        />
      )}
      {(overview.loading || detail.loading) && !detail.data && <p>Loading…</p>}
      {(overview.error || detail.error) && <p role="alert">The data is unavailable right now.</p>}
      {detail.data && (
        <>
          <SeriesPanel
            label={label}
            lines={detailLines}
            from={shown.from}
            to={shown.to}
            width={width}
            c={c}
            onPick={setPicked}
          />
          <p className="explore-actions">
            <a
              className="explore-export"
              href={exportHref({ variable: view.variable, stations, ...shown })}
              download
              onClick={(e) => {
                e.preventDefault();
                void downloadExport(e.currentTarget.href);
              }}
            >
              Export CSV
            </a>
            <span className="explore-note">
              {detailLines.some((l) => l.raw)
                ? "Click a point, or press Enter on the chart, to see its stored record."
                : "Narrow the window to raw points to open a stored record."}
            </span>
          </p>
          {detailLines.every((l) => l.samples.length === 0) && <p>No data in this window.</p>}
          <ChartTable
            caption={`${label} by time`}
            columns={["Time", ...detailLines.map((l) => l.station)]}
            rows={rows}
          />
          <RecordSheet pick={picked} onClose={closeRecord} />
        </>
      )}
    </div>
  );
}
