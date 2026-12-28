import type { HistoryDay } from "../api/readModels";
import { ChartFrame } from "../ChartLabels";
import type { Label } from "../lib/chartLabels";
import { useUnits } from "../UnitsContext";
import { ChartTable } from "../charts/ChartTable";
import { linearScale, niceDomain } from "../lib/chart";
import { temperature, temperatureValue } from "../lib/units";
import { useReadModel } from "../useReadModel";

const W = 640;
const H = 180;
const LEFT = 34;
const RIGHT = W - 8;
const TOP = 10;
const BOTTOM = H - 22;

/** Today against the Coupeville normal and records, and the month so far (TASK-0026). */
export function ClimateCard() {
  const { data, loading } = useReadModel("climate.json");
  const { units } = useUnits();
  if (!data) {
    return (
      <section className="card" aria-labelledby="climate-heading" aria-busy={loading}>
        <h3 id="climate-heading">Normals and records</h3>
        {!loading && <p>Climate data is unavailable right now.</p>}
      </section>
    );
  }

  const deg = (c: number | null) => temperature(c, units);
  const recs = data.records;
  const broken = data.new_record && recs ? recs[data.new_record] : null;

  return (
    <section className="card climate-card" aria-labelledby="climate-heading">
      <h3 id="climate-heading">Normals and records</h3>
      {broken && (
        <p className="climate-new-record" role="status">
          <strong>New record {data.new_record}</strong> (old: {deg(broken.value_c)}, {broken.year})
        </p>
      )}
      <dl className="climate-facts">
        <div>
          <dt>Normal</dt>
          <dd>
            {deg(data.normal.tmax_c)} / {deg(data.normal.tmin_c)}
          </dd>
        </div>
        {recs && (
          <div>
            <dt>Record</dt>
            <dd>
              {deg(recs.high.value_c)} ({recs.high.year}
              {recs.high.tied ? ", tied" : ""}) / {deg(recs.low.value_c)} ({recs.low.year}
              {recs.low.tied ? ", tied" : ""})
            </dd>
          </div>
        )}
      </dl>
      <p className="climate-station">
        {data.station.name}
        {data.station.period ? `, ${data.station.period}` : ""}. Normals 1991–2020.
      </p>
      <MonthChart days={data.month} />
    </section>
  );
}

function MonthChart({ days }: { days: HistoryDay[] }) {
  const { units } = useUnits();
  if (days.length === 0) return null;
  const v = (c: number | null) => (c === null ? null : temperatureValue(c, units));
  const values = days.flatMap((d) => [
    v(d.tmax_c),
    v(d.tmin_c),
    v(d.normal_tmax_c),
    v(d.normal_tmin_c),
  ]);
  const domain = niceDomain(values, 2, 5);
  const y = linearScale(domain, [BOTTOM, TOP]);
  const count = new Date(`${days[0].date.slice(0, 7)}-01T12:00:00Z`);
  count.setUTCMonth(count.getUTCMonth() + 1, 0);
  const slots = count.getUTCDate();
  const step = (RIGHT - LEFT) / slots;
  const x = (i: number) => LEFT + i * step + step / 2;
  const band = days
    .map((d, i) => (d.normal_tmax_c === null ? null : `${x(i)},${y(v(d.normal_tmax_c)!)}`))
    .filter(Boolean);
  const under = [...days]
    .map((d, i) => (d.normal_tmin_c === null ? null : `${x(i)},${y(v(d.normal_tmin_c)!)}`))
    .filter(Boolean)
    .reverse();
  const month = new Date(`${days[0].date}T12:00:00Z`).toLocaleString("en-US", {
    month: "long",
    timeZone: "UTC",
  });
  const t = (c: number | null) => (c === null ? "—" : temperature(c, units));
  const labels: Label[] = [
    ...domain.map((v): Label => ({
      key: `axis-${v}`,
      x: 0,
      y: y(v),
      text: String(v),
      className: "chart-axis",
      minor: true,
      anchor: "start",
      align: "middle",
    })),
    ...[1, 8, 15, 22, 29]
      .filter((n) => n <= slots)
      .map((n): Label => ({
        key: `day-${n}`,
        x: x(n - 1),
        y: H - 2,
        text: String(n),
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
          aria-label={`${month}: daily highs and lows against the normal range`}
        >
          {band.length > 1 && (
            <polygon className="climate-band" points={[...band, ...under].join(" ")} />
          )}
          {days.map((d, i) =>
            d.tmax_c === null || d.tmin_c === null ? null : (
              <rect
                key={d.date}
                className="climate-bar"
                data-date={d.date}
                data-kind={d.sources.temperature?.kind}
                x={x(i) - step * 0.3}
                width={step * 0.6}
                y={y(v(d.tmax_c)!)}
                height={Math.max(1, y(v(d.tmin_c)!) - y(v(d.tmax_c)!))}
              >
                <title>
                  {d.date}: {temperature(d.tmax_c, units)} / {temperature(d.tmin_c, units)}
                </title>
              </rect>
            ),
          )}
        </svg>
      </ChartFrame>
      <ChartTable
        caption={`${month}: daily highs and lows against normal`}
        columns={["Day", "High", "Low", "Normal high", "Normal low"]}
        rows={days.map((d) => ({
          key: d.date,
          cells: [
            String(Number(d.date.slice(8, 10))),
            t(d.tmax_c),
            t(d.tmin_c),
            t(d.normal_tmax_c),
            t(d.normal_tmin_c),
          ],
        }))}
      />
    </>
  );
}
