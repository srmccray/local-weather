import { useEffect, useMemo, useState } from "react";
import "../styles/explorer.css";
import "../styles/explore-views.css";
import "../styles/explore-long.css";
import { fetchStations, type Station } from "./api";
import { CalendarView } from "./CalendarView";
import { CoverageView } from "./CoverageView";
import { SeriesView } from "./SeriesView";
import { WindRoseView } from "./WindRoseView";
import { MAX_STATIONS, PRESETS, type Preset, type View, type ViewName, useHashView } from "./route";
import { VARIABLES, variable as variableOf } from "./variables";

const VIEW_LABEL: Record<ViewName, string> = {
  series: "Series",
  calendar: "Calendar",
  wind: "Wind rose",
  coverage: "Coverage",
};

/** The variable a view needs: a daily one for the calendar, wind speed for the rose. */
export function switchView(view: View, next: ViewName): View {
  if (next === "calendar" && !variableOf(view.variable).daily) {
    return { ...view, view: next, variable: "daily.tmax_c", stations: [], brush: null };
  }
  if (next === "wind" && view.variable !== "wind_speed_ms") {
    return { ...view, view: next, variable: "wind_speed_ms", stations: [], brush: null };
  }
  return { ...view, view: next };
}

const PRESET_LABEL: Record<Preset, string> = {
  "24h": "24 h",
  "7d": "7 d",
  "30d": "30 d",
  "1y": "1 y",
  all: "All",
};

/** Stations that can show ``id``: history sources for daily variables, stations otherwise. */
export function eligible(stations: Station[], id: string): Station[] {
  const daily = variableOf(id).daily;
  return stations.filter((s) => (s.kind === "daily") === daily && s.variables.includes(id));
}

function useStations() {
  const [state, setState] = useState<{ stations: Station[] | null; error: boolean }>({
    stations: null,
    error: false,
  });
  useEffect(() => {
    const abort = new AbortController();
    fetchStations(abort.signal)
      .then((stations) => setState({ stations, error: false }))
      .catch(() => !abort.signal.aborted && setState({ stations: [], error: true }));
    return () => abort.abort();
  }, []);
  return state;
}

function rangeText(range: View["range"]): string {
  if (typeof range !== "string") return `${range.from} to ${range.to}`;
  return range === "all" ? "the whole record" : `the last ${PRESET_LABEL[range]}`;
}

/** The Data page (TASK-0076, ADR-0028): pickers and the panel area the views fill. */
export default function Explorer() {
  const [view, setView] = useHashView();
  const { stations, error } = useStations();
  const choices = useMemo(() => eligible(stations ?? [], view.variable), [stations, view.variable]);
  const chosen = view.stations.filter((s) => choices.some((c) => c.station === s));
  const earliest = useMemo(() => {
    const firsts = choices
      .filter((c) => chosen.includes(c.station))
      .map((c) => Date.parse(c.first));
    return firsts.length ? new Date(Math.min(...firsts)) : null;
    // ``chosen`` is derived from ``view.stations`` each render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [choices, view.stations.join(",")]);

  // With nothing chosen yet, start on the first station that has the variable.
  useEffect(() => {
    if (stations && chosen.length === 0 && choices.length > 0) {
      setView({ ...view, stations: [choices[0].station] });
    }
  }, [stations, chosen.length, choices, view, setView]);

  const toggle = (station: string, on: boolean) =>
    setView({
      ...view,
      stations: on
        ? [...chosen, station].slice(0, MAX_STATIONS)
        : chosen.filter((s) => s !== station),
      brush: null,
    });

  const [from, setFrom] = useState(typeof view.range === "string" ? "" : view.range.from);
  const [to, setTo] = useState(typeof view.range === "string" ? "" : view.range.to);
  const applyDates = (f: string, t: string) => {
    setFrom(f);
    setTo(t);
    if (f && t && f <= t) setView({ ...view, range: { from: f, to: t }, brush: null });
  };

  const label = variableOf(view.variable).label;
  const source = choices.find((c) => c.station === chosen[0]);
  const thisYear = new Date().getUTCFullYear();
  const selectedYears = {
    first: source ? new Date(source.first).getUTCFullYear() : thisYear,
    last: source ? new Date(source.last).getUTCFullYear() : thisYear,
  };
  return (
    <main className="shell-main explorer lw-explorer" id="main">
      <div className="explore-head">
        <h2>Data explorer</h2>
        <a className="explore-back" href="#">
          ← Dashboard
        </a>
      </div>
      <div className="explore-views" role="group" aria-label="View">
        {(Object.keys(VIEW_LABEL) as ViewName[]).map((v) => (
          <button
            key={v}
            type="button"
            aria-pressed={view.view === v}
            onClick={() => setView(switchView(view, v))}
          >
            {VIEW_LABEL[v]}
          </button>
        ))}
      </div>
      <form className="explore-pickers" onSubmit={(e) => e.preventDefault()}>
        {view.view !== "coverage" && (
          <>
            <label className="explore-field">
              <span>Variable</span>
              <select
                value={view.variable}
                onChange={(e) =>
                  setView({ ...view, variable: e.target.value, stations: [], brush: null })
                }
              >
                <optgroup label="Observations">
                  {VARIABLES.filter((v) => !v.daily).map((v) => (
                    <option key={v.id} value={v.id}>
                      {v.label}
                    </option>
                  ))}
                </optgroup>
                <optgroup label="Daily history">
                  {VARIABLES.filter((v) => v.daily).map((v) => (
                    <option key={v.id} value={v.id}>
                      {v.label}
                    </option>
                  ))}
                </optgroup>
              </select>
            </label>
            <fieldset className="explore-field explore-stations">
              <legend>
                {variableOf(view.variable).daily ? "Sources" : "Stations"} (up to {MAX_STATIONS})
              </legend>
              {stations === null && <p>Loading stations…</p>}
              {error && <p role="alert">Stations are unavailable right now.</p>}
              {stations && !error && choices.length === 0 && (
                <p>No station has reported this yet.</p>
              )}
              {choices.map((s) => {
                const on = chosen.includes(s.station);
                return (
                  <label key={s.station} className="explore-check">
                    <input
                      type="checkbox"
                      checked={on}
                      disabled={!on && chosen.length >= MAX_STATIONS}
                      onChange={(e) => toggle(s.station, e.target.checked)}
                    />
                    {s.station}
                  </label>
                );
              })}
            </fieldset>
          </>
        )}
        <fieldset className="explore-field explore-range">
          <legend>Range</legend>
          <div className="explore-presets">
            {PRESETS.map((p) => (
              <button
                key={p}
                type="button"
                aria-pressed={view.range === p}
                onClick={() => setView({ ...view, range: p, brush: null })}
              >
                {PRESET_LABEL[p]}
              </button>
            ))}
          </div>
          <label className="explore-date">
            <span>From</span>
            <input type="date" value={from} onChange={(e) => applyDates(e.target.value, to)} />
          </label>
          <label className="explore-date">
            <span>To</span>
            <input type="date" value={to} onChange={(e) => applyDates(from, e.target.value)} />
          </label>
        </fieldset>
      </form>
      <section className="explore-panels" aria-label={VIEW_LABEL[view.view] ?? "Charts"}>
        {view.view === "coverage" && <CoverageView view={view} />}
        {view.view === "calendar" && !variableOf(view.variable).daily && (
          <p>The calendar shows daily history: pick a daily value such as Daily high.</p>
        )}
        {view.view === "calendar" && variableOf(view.variable).daily && (
          <CalendarView
            view={view}
            station={chosen[0] ?? null}
            first={selectedYears.first}
            last={selectedYears.last}
            onView={setView}
          />
        )}
        {view.view === "wind" && <WindRoseView view={view} station={chosen[0] ?? null} />}
        {view.view === "series" && (
          <>
            <p className="explore-summary">
              {chosen.length
                ? `${label} for ${chosen.join(", ")}, over ${rangeText(view.range)}.`
                : `Choose at least one ${variableOf(view.variable).daily ? "source" : "station"}.`}
            </p>
            <SeriesView view={view} stations={chosen} earliest={earliest} onView={setView} />
          </>
        )}
      </section>
    </main>
  );
}
