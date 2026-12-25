/** Formatting for the marine card (TASK-0024): NWS wording, kept in knots and feet. */
import type { MarineWaves, MarineWind } from "../api/readModels";

const range = (low: number, high: number) => (low === high ? `${low}` : `${low}–${high}`);

/** "SE 10–15 kt", "S 25–35 kt, gusts 45", "Variable 5 kt", "Light". */
export function windText(w: MarineWind | null): string {
  if (!w) return "—";
  if (w.direction === null) return "Light";
  const direction = w.direction === "variable" ? "Variable" : w.direction;
  const gusts = w.gust_kt === null ? "" : `, gusts ${w.gust_kt}`;
  const speeds = w.min_kt === 0 ? `${w.max_kt} kt or less` : `${range(w.min_kt, w.max_kt)} kt`;
  return `${direction} ${speeds}${gusts}`;
}

/** "2 ft or less", "3–4 ft", "3 ft". */
export function wavesText(v: MarineWaves | null): string {
  if (!v) return "—";
  return v.min_ft === 0 ? `${v.max_ft} ft or less` : `${range(v.min_ft, v.max_ft)} ft`;
}

/** The model hour at or just before ``now`` (hours are sorted). */
export function hourAt<T extends { time: string }>(hours: T[], now: number): T | null {
  let found: T | null = null;
  for (const h of hours) {
    if (Date.parse(h.time) <= now) found = h;
    else break;
  }
  return found ?? hours[0] ?? null;
}
