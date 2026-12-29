import { useEffect, useState } from "react";
import { AlertDialog, useDialog } from "../AlertDialog";
import { useTheme } from "../ThemeContext";
import { useUnits } from "../UnitsContext";
import { linePath, linearScale, niceDomain, nightIntervals } from "../lib/chart";
import { ChartFrame } from "../ChartLabels";
import type { Label } from "../lib/chartLabels";
import { ChartTable } from "../charts/ChartTable";
import { ageMinutes, ageText } from "../lib/freshness";
import { SITE_TZ, clockTime, shortDate } from "../lib/time";
import { height, heightValue } from "../lib/units";
import { useReadModel } from "../useReadModel";
import {
  SURGE_CURVE_M,
  coastalFlood,
  direction,
  heightAt,
  kingAhead,
  samples,
  toExtremes,
  whenWord,
} from "./tideCurve";

const W = 720;
const H = 200;
const LEFT = 40;
const RIGHT = W - 12;
const TOP = 26;
const BOTTOM = H - 22;
const HOUR = 3_600_000;
const BACK = 6 * HOUR;
const AHEAD = 42 * HOUR;
const STEP = 10 * 60_000;

/** Greenbank's tide curve with king-tide and coastal-flood flags (TASK-0021). */
export function TideCard() {
  const { data, loading } = useReadModel("tides.json");
  const alerts = useReadModel("alerts.json").data?.alerts ?? [];
  const { almanac } = useTheme();
  const { units } = useUnits();
  const dialog = useDialog();
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 60_000);
    return () => window.clearInterval(timer);
  }, []);

  const xs = toExtremes(data?.extremes ?? []);
  const flood = coastalFlood(alerts);
  if (!data || xs.length < 2) {
    return (
      <section className="card" aria-labelledby="tide-heading" aria-busy={loading}>
        <h3 id="tide-heading">Tides</h3>
        {!loading && <p>The tide predictions are unavailable right now.</p>}
      </section>
    );
  }

  const start = now - BACK;
  const end = now + AHEAD;
  const curve = samples(xs, start, end, STEP);
  const latest = data.water_level?.latest ?? null;
  const surge = latest?.surge_m ?? null;
  const withSurge = surge !== null && Math.abs(surge) >= SURGE_CURVE_M;
  const shown = (v: number | null) => (v === null ? null : heightValue(v, units));
  const values = curve.map((s) => shown(s.h));
  const surged = withSurge ? curve.map((s) => shown(s.h === null ? null : s.h + surge)) : [];
  const yDomain = niceDomain([...values, ...surged], 0.3, 1);
  const y = linearScale(yDomain, [BOTTOM, TOP]);
  const x = linearScale([start, end], [LEFT, RIGHT]);
  const xi = (i: number) => x(curve[i].t);
  const nowH = heightAt(now, xs);
  const dir = direction(now, xs);
  const inWindow = xs.filter((e) => e.t >= start && e.t <= end);
  const nights = nightIntervals(almanac.data?.days ?? [], start, end);
  const upcoming = xs.filter((e) => e.t >= now).slice(0, 4);
  const king = kingAhead(xs, now);
  const nowText = nowH === null ? "—" : `${height(nowH, units)} and ${dir ?? "steady"}`;

  const labels: Label[] = [
    ...[yDomain[0], yDomain[1]].map((v): Label => ({
      key: `axis-${v}`,
      x: 0,
      y: y(v),
      text: String(v),
      className: "chart-axis",
      minor: true,
      anchor: "start",
      align: "middle",
    })),
    ...inWindow.map((e): Label => {
      const at = y(heightValue(e.h, units));
      const high = e.kind === "high";
      return {
        key: `tide-${e.t}`,
        x: x(e.t),
        y: high ? at - 6 : at + 6,
        text: `${e.king ? "King tide " : ""}${clockTime(new Date(e.t).toISOString())}`,
        className: e.king ? "tide-label tide-king" : "tide-label",
        align: high ? "baseline" : "top",
        priority: e.king,
      };
    }),
  ];
  return (
    <section className="card tide-card" aria-labelledby="tide-heading">
      <div className="tide-head">
        <h3 id="tide-heading">Tides</h3>
        {flood && (
          <button type="button" className="tide-flood" aria-haspopup="dialog" onClick={dialog.open}>
            Coastal Flood
          </button>
        )}
      </div>
      <p className="tide-now">
        Now <strong>{nowText}</strong> at Greenbank
      </p>
      {king && (
        <p className="tide-king-note">
          <strong className="tide-king">King tide</strong> {whenWord(king.t, now)} at{" "}
          {clockTime(new Date(king.t).toISOString())}, {height(king.h, units)}
        </p>
      )}
      <ChartFrame viewW={W} viewH={H} labels={labels}>
        <svg
          viewBox={`0 0 ${W} ${H}`}
          className="tide-chart"
          role="img"
          aria-label={`Tide curve for the next 42 hours. Now ${nowText}.`}
        >
          {nights.map((n) => (
            <rect
              key={n.start}
              className="chart-night"
              x={x(n.start)}
              width={x(n.end) - x(n.start)}
              y={0}
              height={H}
            />
          ))}
          {withSurge && <path d={linePath(surged, xi, y)} className="tide-surge" />}
          <path d={linePath(values, xi, y)} className="tide-line" pathLength={1} data-draw="" />
          {inWindow.map((e) => (
            <g key={e.t} className="tide-extreme" data-king={e.king || undefined}>
              <circle cx={x(e.t)} cy={y(heightValue(e.h, units))} r={3} />
            </g>
          ))}
          {nowH !== null && (
            <g className="tide-now-marker">
              <line x1={x(now)} x2={x(now)} y1={TOP - 8} y2={BOTTOM} />
              <circle cx={x(now)} cy={y(heightValue(nowH, units))} r={5} />
            </g>
          )}
        </svg>
      </ChartFrame>
      <ChartTable
        caption="Tide highs and lows in the chart's 42 hours"
        columns={["Time", "Tide", "Height"]}
        rows={inWindow.map((e) => ({
          key: String(e.t),
          cells: [
            new Date(e.t).toLocaleString("en-US", {
              weekday: "short",
              hour: "numeric",
              minute: "2-digit",
              timeZone: SITE_TZ,
            }),
            `${e.kind === "high" ? "High" : "Low"}${e.king ? " (king tide)" : ""}`,
            height(e.h, units),
          ],
        }))}
      />
      <ul className="tide-list" aria-label="Next tides">
        {upcoming.map((e) => (
          <li key={e.t} data-king={e.king || undefined}>
            {/* The badge follows the kind, so it is never alone on a line (TASK-0129). */}
            <span className="tide-kind">{e.kind === "high" ? "High" : "Low"}</span>{" "}
            {e.king && <strong className="tide-king">King tide </strong>}
            <span className="tide-when">{shortDate(new Date(e.t).toISOString())}</span>{" "}
            <span className="tide-when">
              {clockTime(new Date(e.t).toISOString())}, {height(e.h, units)}
            </span>
          </li>
        ))}
      </ul>
      {latest && surge !== null && data.water_level && (
        <p className="tide-surge-text">
          Running {height(Math.abs(surge), units)} {surge >= 0 ? "above" : "below"} predicted at
          Port Townsend, {ageText(ageMinutes(latest.time, new Date(now)))}
          {withSurge && <span className="tide-estimate"> (dashed: estimate with surge)</span>}
        </p>
      )}
      {flood && <AlertDialog alerts={[flood]} title="Coastal flood alert" dialog={dialog} />}
    </section>
  );
}
