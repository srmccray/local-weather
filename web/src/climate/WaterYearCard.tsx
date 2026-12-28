import type { WaterYear } from "../api/readModels";
import { ChartFrame } from "../ChartLabels";
import type { Label } from "../lib/chartLabels";
import { useUnits } from "../UnitsContext";
import { ChartTable } from "../charts/ChartTable";
import { linearScale, niceDomain } from "../lib/chart";
import { precipitationValue, rainTotal as precipitation } from "../lib/units";
import { useReadModel } from "../useReadModel";

const W = 640;
const H = 160;
const LEFT = 34;
const RIGHT = W - 8;
const TOP = 10;
const BOTTOM = H - 22;
const SOURCE: Record<string, string> = {
  "cocorahs-greenbank": "CoCoRaHS Greenbank",
  "nws-observed": "our airport observations",
  era5: "ERA5 (modelled)",
  "acis-coupeville": "Coupeville",
};

/** "14.2 in since Oct 1 · 120% of normal", with the cumulative curve (TASK-0027). */
export function WaterYearCard() {
  const { data, loading } = useReadModel("climate.json");
  const { units } = useUnits();
  const wy = data?.water_year;
  if (!wy) {
    return (
      <section className="card" aria-labelledby="water-year-heading" aria-busy={loading}>
        <h3 id="water-year-heading">Water year</h3>
        {!loading && <p>Water-year rain is unavailable right now.</p>}
      </section>
    );
  }
  const sources = Object.entries(wy.sources)
    .sort((a, b) => b[1] - a[1])
    .map(([s, n]) => `${SOURCE[s] ?? s} (${n} ${n === 1 ? "day" : "days"})`)
    .join(", ");
  return (
    <section className="card water-year-card" aria-labelledby="water-year-heading">
      <h3 id="water-year-heading">Water year {wy.water_year}</h3>
      <p className="water-year-total">
        <strong>{precipitation(wy.total_mm, units)}</strong> since Oct 1
        {wy.percent_of_normal !== null && <> · {wy.percent_of_normal}% of normal</>}
      </p>
      <p className="climate-station">
        Normal to date {precipitation(wy.normal_to_date_mm, units)}.
        {wy.missing_days > 0 &&
          ` ${wy.missing_days} ${wy.missing_days === 1 ? "day has" : "days have"} no rain report.`}
      </p>
      {wy.context && (
        <p className="water-year-context">
          {ordinal(wy.context.rank)} wettest of {wy.context.of} to date. Wettest year{" "}
          {wy.context.wettest.water_year} ({precipitation(wy.context.wettest.total_mm, units)}),
          driest {wy.context.driest.water_year} ({precipitation(wy.context.driest.total_mm, units)}
          ). Coupeville, {wy.context.first_year}–{wy.context.last_year}.
        </p>
      )}
      <Curve wy={wy} />
      <p className="climate-station">Solid: this year. Dashed: the 1991–2020 normal.</p>
      {sources && <p className="climate-station">Rain from {sources}.</p>}
    </section>
  );
}

function ordinal(n: number): string {
  const tens = n % 100;
  const suffix = tens >= 11 && tens <= 13 ? "th" : (["th", "st", "nd", "rd"][n % 10] ?? "th");
  return `${n}${suffix}`;
}

function Curve({ wy }: { wy: WaterYear }) {
  const { units } = useUnits();
  if (wy.series.length < 2) return null;
  const v = (mm: number) => precipitationValue(mm, units);
  const top = wy.series[wy.series.length - 1];
  const domain = niceDomain(
    [0, v(top.cumulative_mm), v(top.normal_mm)],
    0,
    units === "US" ? 2 : 50,
  );
  const y = linearScale([0, domain[1]], [BOTTOM, TOP]);
  const x = linearScale([0, 364], [LEFT, RIGHT]);
  const line = (key: "cumulative_mm" | "normal_mm") =>
    wy.series.map((p, i) => `${x(i).toFixed(1)},${y(v(p[key])).toFixed(1)}`).join(" ");
  const months = ["Oct", "Dec", "Feb", "Apr", "Jun", "Aug"];
  // One row per month end (and the latest day), so the table stays short.
  const monthEnds = wy.series.filter(
    (p, i) =>
      i === wy.series.length - 1 || wy.series[i + 1].date.slice(0, 7) !== p.date.slice(0, 7),
  );
  const labels: Label[] = [
    ...[0, domain[1]].map((v): Label => ({
      key: `axis-${v}`,
      x: 0,
      y: y(v),
      text: String(v),
      className: "chart-axis",
      minor: true,
      anchor: "start",
      align: "middle",
    })),
    ...months.map((m, i): Label => ({
      key: `month-${m}`,
      x: x(i * 61),
      y: H - 2,
      text: m,
      className: "chart-axis climate-day",
    })),
  ];
  return (
    <>
      <ChartFrame viewW={W} viewH={H} labels={labels}>
        <svg
          viewBox={`0 0 ${W} ${H}`}
          className="climate-chart"
          role="img"
          aria-label={`Rain since October 1: ${precipitation(wy.total_mm, units)} against a normal of ${precipitation(wy.normal_to_date_mm, units)}`}
        >
          <polyline className="water-year-normal" points={line("normal_mm")} />
          <polyline className="water-year-observed" points={line("cumulative_mm")} />
        </svg>
      </ChartFrame>
      <ChartTable
        caption="Rain since October 1, month by month, against normal"
        columns={["Through", "This year", "Normal"]}
        rows={monthEnds.map((p) => ({
          key: p.date,
          cells: [
            new Date(`${p.date}T12:00:00Z`).toLocaleDateString("en-US", {
              month: "short",
              day: "numeric",
              timeZone: "UTC",
            }),
            precipitation(p.cumulative_mm, units),
            precipitation(p.normal_mm, units),
          ],
        }))}
      />
    </>
  );
}
