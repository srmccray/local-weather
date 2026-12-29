import type { RainScore, SelectionScore, TemperatureScore, Verification } from "../api/readModels";
import { useForecastSource } from "../forecast/ForecastSourceContext";
import { sourceLine, type ForecastChoice } from "../forecast/selection";
import { useUnits } from "../UnitsContext";
import type { UnitSystem } from "../lib/units";
import { useReadModel } from "../useReadModel";
import {
  LEADS,
  WINDOW_DAYS,
  biasMark,
  errorText,
  headline,
  skillText,
  sourceName,
  sources,
} from "./rank";

/** "Who forecasts my house best?" from verification.json (TASK-0059). */
export function VerificationCard() {
  const { data, loading } = useReadModel("verification.json");
  const { units } = useUnits();
  const { choice } = useForecastSource();
  if (!data) {
    return (
      <section
        className="card verification-card"
        aria-labelledby="verification-heading"
        aria-busy={loading}
      >
        <h3 id="verification-heading">Who forecasts my house best?</h3>
        {!loading && <p>Forecast scores are not available yet.</p>}
      </section>
    );
  }
  const days = data.window.days_with_pairs;
  return (
    <section className="card verification-card" aria-labelledby="verification-heading">
      <h3 id="verification-heading">Who forecasts my house best?</h3>
      <p className="verification-headline">{headline(data.temperature, days, units)}</p>
      <InUseLines selection={data.selection ?? []} choice={choice} units={units} />
      {data.temperature.length > 0 && (
        <div
          className="verification-scroll"
          role="region"
          aria-label="Temperature scores"
          tabIndex={0}
        >
          <TemperatureTable
            rows={data.temperature}
            units={units}
            inUse={shownKey(data.selection, "temperature", choice)}
          />
        </div>
      )}
      <RainSkill
        rows={data.rain.filter((r) => r.lead_h === 24)}
        inUse={shownKey(data.selection, "rain_chance", choice)}
      />
      <Footnote doc={data} />
    </section>
  );
}

/** The source whose values are shown for ``variable``: the pick, or NWS by setting. */
function shownKey(
  selection: SelectionScore[] | undefined,
  variable: SelectionScore["variable"],
  choice: ForecastChoice,
): string | null {
  const pick = selection?.find((s) => s.variable === variable);
  if (!pick) return null;
  return choice === "nws" ? "nws/gridpoint" : `${pick.source}/${pick.model}`;
}

/** Why each variable comes from where it does (TASK-0120). */
function InUseLines({
  selection,
  choice,
  units,
}: {
  selection: SelectionScore[];
  choice: ForecastChoice;
  units: UnitSystem;
}) {
  if (selection.length === 0) return null;
  return (
    <ul className="verification-in-use" aria-label="Forecast in use">
      {selection.map((s) => (
        <li key={s.variable}>
          {sourceLine({ ...s, filled_hours: 0, stale: false }, choice, units)}
        </li>
      ))}
    </ul>
  );
}

function InUseBadge() {
  return <span className="verification-badge">In use</span>;
}

function TemperatureTable({
  rows,
  units,
  inUse,
}: {
  rows: TemperatureScore[];
  units: UnitSystem;
  inUse: string | null;
}) {
  const cell = (source: string, model: string, lead: number) =>
    rows.find((r) => r.source === source && r.model === model && r.lead_h === lead);
  return (
    <table className="verification-table">
      <caption>Average temperature error by how far ahead the forecast was made</caption>
      <thead>
        <tr>
          <th scope="col">Source</th>
          {LEADS.map((lead) => (
            <th scope="col" key={lead}>
              {lead} h
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {sources(rows).map((s) => (
          <tr key={`${s.source}/${s.model}`}>
            <th scope="row">
              {sourceName(s)}
              {inUse === `${s.source}/${s.model}` && <InUseBadge />}
            </th>
            {LEADS.map((lead) => (
              <Score key={lead} row={cell(s.source, s.model, lead)} units={units} />
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function Score({ row, units }: { row: TemperatureScore | undefined; units: UnitSystem }) {
  if (!row) return <td>—</td>;
  if (row.pending) {
    return (
      <td className="verification-pending">
        — <span className="verification-n">n = {row.n}</span>
      </td>
    );
  }
  const bias = biasMark(row.bias_c, units);
  return (
    <td data-rank={row.rank ?? undefined}>
      {errorText(row.mae_c, units)}
      {bias.arrow && (
        <span
          className={`verification-bias ${row.bias_c > 0 ? "warm" : "cool"}`}
          aria-hidden="true"
        >
          {" "}
          {bias.arrow}
        </span>
      )}
      <span className="visually-hidden">, {bias.label}</span>
      {row.rank === 1 && <span className="verification-best"> best</span>}
    </td>
  );
}

const BAR_W = 200;
const BAR_H = 12;

function RainSkill({ rows, inUse }: { rows: RainScore[]; inUse: string | null }) {
  if (rows.length === 0) return null;
  const ordered = [...rows].sort(
    (a, b) =>
      (a.rank ?? Infinity) - (b.rank ?? Infinity) || sourceName(a).localeCompare(sourceName(b)),
  );
  return (
    <div className="verification-rain">
      <h4>Rain chance at 24 h</h4>
      <p className="climate-station">
        The centre line is “no better than the usual chance”. A routine airport report with no rain
        counts as a dry hour.
      </p>
      <ul>
        {ordered.map((r) => {
          const text = skillText(r);
          const skill = r.pending || r.skill === null ? 0 : Math.max(-1, Math.min(1, r.skill));
          const mid = BAR_W / 2;
          const width = Math.abs(skill) * mid;
          return (
            <li key={`${r.source}/${r.model}`}>
              <span className="verification-rain-name">
                {sourceName(r)}
                {inUse === `${r.source}/${r.model}` && <InUseBadge />}
              </span>
              <svg
                viewBox={`0 0 ${BAR_W} ${BAR_H}`}
                width={BAR_W}
                height={BAR_H}
                role="img"
                aria-label={`${sourceName(r)}: ${text}`}
              >
                {width > 0 && (
                  <rect
                    className={skill > 0 ? "skill-better" : "skill-worse"}
                    x={skill > 0 ? mid : mid - width}
                    y={1}
                    width={width}
                    height={BAR_H - 2}
                  />
                )}
                <line className="skill-zero" x1={mid} x2={mid} y1={0} y2={BAR_H} />
              </svg>
              <span className="verification-rain-text">{text}</span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

function Footnote({ doc }: { doc: Verification }) {
  const start = doc.window.start.slice(0, 10);
  const end = doc.window.end.slice(0, 10);
  const stations = doc.stations.length ? doc.stations.join(", ") : "no stations yet";
  return (
    <p className="climate-station verification-footnote">
      Scored against {stations}, {start} to {end} ({doc.window.days_with_pairs} of about{" "}
      {WINDOW_DAYS} days). A model, not a guarantee.
    </p>
  );
}
