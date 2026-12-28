/** The last 30 days in one line (TASK-0099). Pure. */
import type { HistoryDay } from "../api/readModels";
import { rainTotal, temperatureDelta, type UnitSystem } from "../lib/units";

export const WINDOW = 30;

export type Last30 = {
  /** Mean of the daily means minus the mean of the normals, over days with both. */
  anomalyC: number | null;
  /** Rain over the days with a total, and the normal over those same days. */
  rainMm: number | null;
  normalRainMm: number | null;
  /** Days in the window without a temperature record. */
  missing: number;
};

const dayMean = (d: HistoryDay) =>
  d.tmean_c ?? (d.tmax_c !== null && d.tmin_c !== null ? (d.tmax_c + d.tmin_c) / 2 : null);
const normalMean = (d: HistoryDay) =>
  d.normal_tmax_c !== null && d.normal_tmin_c !== null
    ? (d.normal_tmax_c + d.normal_tmin_c) / 2
    : null;
const mean = (xs: number[]) => xs.reduce((a, b) => a + b, 0) / xs.length;

export function last30(days: HistoryDay[]): Last30 {
  const window = days.slice(-WINDOW);
  const both = window.flatMap((d) => {
    const [m, n] = [dayMean(d), normalMean(d)];
    return m === null || n === null ? [] : [m - n];
  });
  const wet = window.filter((d) => d.precip_mm !== null);
  const normals = wet.filter((d) => d.normal_precip_mm !== null);
  return {
    anomalyC: both.length ? mean(both) : null,
    rainMm: wet.length ? wet.reduce((a, d) => a + d.precip_mm!, 0) : null,
    normalRainMm:
      wet.length && normals.length === wet.length
        ? normals.reduce((a, d) => a + d.normal_precip_mm!, 0)
        : null,
    missing: window.filter((d) => dayMean(d) === null).length,
  };
}

/** "Last 30 days: +2°F vs normal · 3.4 in of rain (normal 4.1 in) · 3 days missing". */
export function last30Text(s: Last30, units: UnitSystem): string {
  const parts: string[] = [];
  if (s.anomalyC !== null) parts.push(`${temperatureDelta(s.anomalyC, units)} vs normal`);
  if (s.rainMm !== null) {
    const normal = s.normalRainMm === null ? "" : ` (normal ${rainTotal(s.normalRainMm, units)})`;
    parts.push(`${rainTotal(s.rainMm, units)} of rain${normal}`);
  }
  if (parts.length === 0) return "Last 30 days: no records yet";
  if (s.missing > 0) parts.push(`${s.missing} ${s.missing === 1 ? "day" : "days"} missing`);
  return `Last 30 days: ${parts.join(" · ")}`;
}
