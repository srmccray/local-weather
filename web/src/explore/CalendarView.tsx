import { useMemo } from "react";
import { ChartTable } from "../charts/ChartTable";
import { monthLabels, weeks } from "../history/calendar";
import { useUnits } from "../UnitsContext";
import { fetchSeries } from "./api";
import { bin, isWater, TEMP_BINS, yearDates, yearOf } from "./calendarBins";
import type { View } from "./route";
import { converter, format } from "./units";
import { useFetch } from "./useFetch";
import { variable as variableOf } from "./variables";

const CELL = 11;
const GAP = 2;
const TOP = 16;
const LEFT = 4;

/** One year of a daily variable as a week-column calendar (TASK-0078). */
export function CalendarView({
  view,
  station,
  first,
  last,
  onView,
}: {
  view: View;
  station: string | null;
  first: number;
  last: number;
  onView: (v: View) => void;
}) {
  const { units } = useUnits();
  const year = Math.min(last, Math.max(first, yearOf(view.range, last)));
  const dates = useMemo(() => yearDates(year), [year]);
  const doc = useFetch(station && `${view.variable}|${station}|${year}`, (signal) =>
    fetchSeries(
      {
        variable: view.variable,
        stations: [station as string],
        from: new Date(Date.UTC(year, 0, 1)),
        to: new Date(Date.UTC(year, 11, 31, 23, 59, 59)),
        buckets: 400,
      },
      signal,
    ),
  );
  const setYear = (y: number) =>
    onView({ ...view, range: { from: `${y}-01-01`, to: `${y}-12-31` }, brush: null });
  const label = variableOf(view.variable).label;
  const water = isWater(view.variable);

  const byDate = new Map<string, number>();
  for (const p of doc.data?.series[0]?.points ?? []) byDate.set(p.t.slice(0, 10), p.v);
  const values = [...byDate.values()];
  const lo = values.length ? Math.min(...values) : 0;
  const hi = values.length ? Math.max(...values) : 0;
  const c = converter(doc.data?.unit ?? "", units);
  const cols = weeks(dates);
  const width = LEFT + cols.length * (CELL + GAP);
  const height = TOP + 7 * (CELL + GAP);

  return (
    <div className="explore-calendar">
      <div className="explore-year" role="group" aria-label="Year">
        <button type="button" onClick={() => setYear(year - 1)} disabled={year <= first}>
          ← {year - 1}
        </button>
        <strong>{year}</strong>
        <button type="button" onClick={() => setYear(year + 1)} disabled={year >= last}>
          {year + 1} →
        </button>
      </div>
      {!station && <p>Choose a history source.</p>}
      {doc.loading && !doc.data && <p>Loading…</p>}
      {doc.error && <p role="alert">The history is unavailable right now.</p>}
      {doc.data && (
        <>
          <div
            className="explore-calendar-scroll"
            tabIndex={0}
            role="region"
            aria-label={`${label} calendar`}
          >
            <svg
              viewBox={`0 0 ${width} ${height}`}
              width={width}
              height={height}
              role="img"
              aria-label={`${label} at ${station} for ${year}: ${byDate.size} days${
                values.length ? `, from ${format(lo, c)} to ${format(hi, c)}` : ""
              }`}
            >
              {monthLabels(cols).map((m) => (
                <text key={m.week} className="explore-axis" x={LEFT + m.week * (CELL + GAP)} y={11}>
                  {m.label}
                </text>
              ))}
              {cols.map((col, w) =>
                col.map((d, r) => {
                  if (!d) return null;
                  const v = byDate.get(d);
                  return (
                    <rect
                      key={d}
                      className="calendar-day"
                      data-bin={
                        v === undefined ? "none" : `${water ? "w" : "t"}${bin(v, lo, hi, water)}`
                      }
                      x={LEFT + w * (CELL + GAP)}
                      y={TOP + r * (CELL + GAP)}
                      width={CELL}
                      height={CELL}
                      rx={2}
                    >
                      <title>{`${d}: ${v === undefined ? "no data" : format(v, c)}`}</title>
                    </rect>
                  );
                }),
              )}
            </svg>
          </div>
          <p className="explore-note">
            {water
              ? `Lightest: none. Darkest: up to ${format(hi, c)}.`
              : `${TEMP_BINS} steps from ${format(lo, c)} (coolest) to ${format(hi, c)} (warmest).`}{" "}
            Outlined days have no data.
          </p>
          <ChartTable
            caption={`${label} at ${station}, ${year}`}
            columns={["Date", label]}
            rows={dates
              .filter((d) => byDate.has(d))
              .map((d) => ({ key: d, cells: [d, format(byDate.get(d) as number, c)] }))}
          />
        </>
      )}
    </div>
  );
}
