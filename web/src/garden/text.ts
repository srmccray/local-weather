/** Garden card wording (TASK-0083). Pure. Degree days are °F-days; metric shows °C-days. */
import type { Garden } from "../api/readModels";
import type { UnitSystem } from "../lib/units";

const fmt = new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 });

/** °F-days in the owner's units: the number and its unit label. */
export function degreeDays(f: number, units: UnitSystem): string {
  return `${fmt.format(units === "US" ? f : (f * 5) / 9)} GDD${units === "US" ? "" : " (°C)"}`;
}

/** "1,234 GDD since Jan 1, 120 ahead of normal" and its variants. */
export function gddText(g: Garden["gdd"], units: UnitSystem): string {
  const total = `${degreeDays(g.total_f, units)} since Jan 1`;
  if (g.normal_f === null) return `${total}. No normal for these days.`;
  const diff = g.total_f - g.normal_f;
  const size = Math.round(units === "US" ? Math.abs(diff) : (Math.abs(diff) * 5) / 9);
  if (size === 0) return `${total}, level with normal.`;
  return `${total}, ${fmt.format(size)} ${diff > 0 ? "ahead of" : "behind"} normal.`;
}

/** "412 chill hours since Nov 1 (18 estimated)". */
export function chillText(c: Garden["chill"]): string {
  const est =
    c.estimated > 0 ? ` (${fmt.format(c.estimated)} estimated from station readings)` : "";
  return `${fmt.format(c.hours)} chill ${c.hours === 1 ? "hour" : "hours"} since Nov 1${est}.`;
}

const weekday = new Intl.DateTimeFormat("en-US", { weekday: "short", timeZone: "UTC" });

/** "Mon" for a YYYY-MM-DD date, read as a calendar date. */
export function dayLabel(date: string): string {
  return weekday.format(new Date(`${date}T12:00:00Z`));
}
