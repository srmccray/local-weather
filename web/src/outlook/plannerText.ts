/** "Good day for…" wording (TASK-0085). Pure; times are in the site's zone. */
import type { PlannerActivity, PlannerWindow } from "../api/readModels";
import { localDate } from "../lib/chart";
import { SITE_TZ } from "../lib/time";

const hourParts = new Intl.DateTimeFormat("en-US", { hour: "numeric", timeZone: SITE_TZ });
const weekday = new Intl.DateTimeFormat("en-US", { weekday: "short", timeZone: SITE_TZ });

/** Whole local days from `now` to `t`: 0 today, 1 tomorrow. */
function dayOffset(t: Date, now: Date): number {
  return Math.round(
    (Date.parse(localDate(t.toISOString())) - Date.parse(localDate(now.toISOString()))) /
      86_400_000,
  );
}

function dayWord(t: Date, now: Date): string {
  const days = dayOffset(t, now);
  if (days === 0) return "today";
  if (days === 1) return "tomorrow";
  return weekday.format(t);
}

/** "11 AM" split into its number and "AM" or "PM". */
function clock(t: Date): { hour: string; half: string } {
  const p = Object.fromEntries(hourParts.formatToParts(t).map((x) => [x.type, x.value]));
  return { hour: p.hour, half: p.dayPeriod };
}

/** "tomorrow 11 AM–4 PM", "today 2–5 PM", "Sat 11 PM–Sun 1 AM". */
export function windowText(w: Pick<PlannerWindow, "start" | "end">, now: Date): string {
  const start = new Date(w.start);
  const end = new Date(w.end);
  const a = clock(start);
  const b = clock(end);
  const day = dayWord(start, now);
  // A window that ends at midnight belongs to that evening, not the next day.
  const sameDay = localDate(new Date(end.getTime() - 1).toISOString()) === localDate(w.start);
  if (!sameDay) return `${day} ${a.hour} ${a.half}–${dayWord(end, now)} ${b.hour} ${b.half}`;
  const from = a.half === b.half ? a.hour : `${a.hour} ${a.half}`;
  return `${day} ${from}–${b.hour} ${b.half}`;
}

const REASON: Record<string, string> = {
  rain: "rain is likely",
  dark: "there is too little daylight",
  "wet ground": "the ground is still wet from rain",
  temperature: "it is too cold or too hot",
  humidity: "it is too humid",
  wind: "it is too windy",
  "falling tide": "no rising tide falls in daylight",
  "small craft advisory": "a small craft advisory is up",
  "forecast gap": "the forecast has gaps",
};

/** Why nothing fits, in words: "it is too humid". */
export const reasonText = (reason: string | null) =>
  reason === null ? "no hours are forecast" : (REASON[reason] ?? reason);

/** "this week" for a horizon five or more days out, otherwise "in the forecast". */
export function horizonText(horizon: string | null | undefined, now: Date): string {
  if (!horizon) return "in the forecast";
  return Date.parse(horizon) - now.getTime() >= 5 * 86_400_000 ? "this week" : "in the forecast";
}

/** "No kayaking window fits this week: no rising tide falls in daylight." */
export function noneText(a: PlannerActivity, horizon: string | null | undefined, now: Date) {
  return `No ${a.label.toLowerCase()} window fits ${horizonText(horizon, now)}: ${reasonText(a.none_because)}.`;
}
