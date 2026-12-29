import { useEffect, useRef, useState } from "react";
import { last30, last30Text } from "./last30";
import { useDialog } from "../AlertDialog";
import type { HistoryDay } from "../api/readModels";
import { useUnits } from "../UnitsContext";
import { shortDate } from "../lib/time";
import { precipitation, speed, temperature } from "../lib/units";
import { useReadModel } from "../useReadModel";
import {
  anomalyBin,
  coverageText,
  monthLabels,
  move,
  rainBin,
  sourceText,
  weekday,
  weeks,
} from "./calendar";

type Metric = "temperature" | "rain";
const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const noon = (date: string) => `${date}T20:00:00Z`;

/** The last year of days as a calendar heatmap, with a drawer per day (TASK-0025). */
export function HistoryHeatmap() {
  const { data, loading } = useReadModel("history.json");
  const { units } = useUnits();
  const [metric, setMetric] = useState<Metric>("temperature");
  const [focus, setFocus] = useState<number | null>(null);
  const [open, setOpen] = useState<HistoryDay | null>(null);
  const [picked, setPicked] = useState("");
  const dialog = useDialog();
  const grid = useRef<HTMLDivElement>(null);
  const days = data?.days ?? [];
  const scroller = useRef<HTMLDivElement>(null);
  // Narrow screens scroll the year: start at the newest weeks.
  useEffect(() => {
    const el = scroller.current;
    if (el) el.scrollLeft = el.scrollWidth;
  }, [days.length]);

  if (days.length === 0) {
    return (
      <section className="card history-card" aria-labelledby="history-heading" aria-busy={loading}>
        <h3 id="history-heading">The last year</h3>
        {!loading && <p>History is unavailable right now.</p>}
      </section>
    );
  }

  const gaps = coverageText(data?.coverage);
  const dates = days.map((d) => d.date);
  const cols = weeks(dates);
  const offset = weekday(dates[0]);
  const current = focus ?? days.length - 1;
  const label = (d: HistoryDay) =>
    metric === "temperature"
      ? `${shortDate(noon(d.date))}: high ${temperature(d.tmax_c, units)}, low ${temperature(d.tmin_c, units)}`
      : `${shortDate(noon(d.date))}: ${precipitation(d.precip_mm, units)} rain`;
  const bin = (d: HistoryDay) =>
    metric === "temperature" ? anomalyBin(d.anomaly_c) : rainBin(d.precip_mm);

  const show = (d: HistoryDay) => {
    setOpen(d);
    dialog.open();
  };
  const onKey = (event: React.KeyboardEvent, index: number) => {
    const next = move(index, event.key, days.length);
    if (next === index) return;
    event.preventDefault();
    setFocus(next);
    grid.current?.querySelector<HTMLButtonElement>(`[data-index="${next}"]`)?.focus();
  };

  return (
    <section className="card history-card" aria-labelledby="history-heading">
      <div className="history-head">
        <h3 id="history-heading">The last year</h3>
        <div className="history-toggle" role="group" aria-label="Colour by">
          {(["temperature", "rain"] as const).map((m) => (
            <button key={m} type="button" aria-pressed={metric === m} onClick={() => setMetric(m)}>
              {m === "temperature" ? "Temperature" : "Rain"}
            </button>
          ))}
        </div>
      </div>
      <p className="history-summary">{last30Text(last30(days), units)}</p>
      <div className="history-scroll" ref={scroller}>
        <div className="history-months" aria-hidden="true">
          {monthLabels(cols).map((m) => (
            <span key={m.week} style={{ gridColumnStart: m.week + 2 }}>
              {m.label}
            </span>
          ))}
        </div>
        <div
          ref={grid}
          className="history-grid"
          role="grid"
          aria-label={
            metric === "temperature"
              ? "Daily temperature against normal, the last year"
              : "Daily rain, the last year"
          }
          data-metric={metric}
        >
          {DAYS.map((name, row) => (
            <div key={name} role="row" className="history-row">
              <span role="rowheader" className="history-day-label">
                {row % 2 === 0 ? name : <span className="visually-hidden">{name}</span>}
              </span>
              {cols.map((col, week) => {
                const date = col[row];
                if (!date)
                  return <span key={week} role="gridcell" className="history-cell history-pad" />;
                const index = week * 7 + row - offset;
                const day = days[index];
                const b = bin(day);
                return (
                  <span key={week} role="gridcell">
                    <button
                      type="button"
                      className="history-cell"
                      data-index={index}
                      data-bin={b ?? "none"}
                      tabIndex={index === current ? 0 : -1}
                      aria-label={label(day)}
                      onFocus={() => setFocus(index)}
                      onKeyDown={(e) => onKey(e, index)}
                      onClick={() => show(day)}
                    />
                  </span>
                );
              })}
            </div>
          ))}
        </div>
      </div>
      <p className="history-legend">
        {metric === "temperature"
          ? "Colour: the day's mean against the 1991–2020 Coupeville normal (blue colder, red warmer)."
          : "Colour: the day's rain (darker is wetter)."}{" "}
        Hollow days have no record.
      </p>
      <form
        className="history-pick"
        onSubmit={(e) => {
          e.preventDefault();
          const day = days.find((d) => d.date === picked);
          if (day) show(day);
        }}
      >
        {/* The heatmap's cells are small; this is their full-size equivalent (WCAG 2.5.8). */}
        <label htmlFor="history-pick-date">Open a day</label>
        <span className="history-pick-row">
          <input
            id="history-pick-date"
            type="date"
            min={dates[0]}
            max={dates[dates.length - 1]}
            value={picked}
            onChange={(e) => setPicked(e.target.value)}
          />
          <button type="submit" disabled={!days.some((d) => d.date === picked)}>
            Open
          </button>
        </span>
      </form>
      {gaps && (
        <p className="history-coverage" data-warn={gaps.warn || undefined}>
          {gaps.text}
        </p>
      )}
      <dialog ref={dialog.ref} className="history-drawer" aria-labelledby="history-day-title">
        {open && (
          <>
            <div className="alert-dialog-head">
              <h2 id="history-day-title">{shortDate(noon(open.date))}</h2>
              <button type="button" onClick={dialog.close}>
                Close
              </button>
            </div>
            <dl className="history-facts">
              <dt>High</dt>
              <dd>{temperature(open.tmax_c, units)}</dd>
              <dt>Low</dt>
              <dd>{temperature(open.tmin_c, units)}</dd>
              <dt>Rain</dt>
              <dd>{precipitation(open.precip_mm, units)}</dd>
              <dt>Gust</dt>
              <dd>{speed(open.gust_ms, units)}</dd>
              <dt>Normal</dt>
              <dd>
                {temperature(open.normal_tmax_c, units)} / {temperature(open.normal_tmin_c, units)}
              </dd>
              {open.hdd !== null && (
                <>
                  <dt>Degree days</dt>
                  <dd>
                    {open.hdd} heating, {open.cdd} cooling
                  </dd>
                </>
              )}
            </dl>
            <p className="history-sources">
              Temperature: {sourceText(open.sources.temperature)}. Rain:{" "}
              {sourceText(open.sources.precip)}.
            </p>
          </>
        )}
      </dialog>
    </section>
  );
}
