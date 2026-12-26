/** What the day sheet shows for one local day (TASK-0070), picked from each read model. */
import type { ForecastHour, SkyDay, TideEvent } from "../api/readModels";
import { localDate } from "../lib/chart";

const longDay = new Intl.DateTimeFormat("en-US", {
  weekday: "long",
  month: "short",
  day: "numeric",
  timeZone: "UTC",
});

/** "Saturday, Dec 26" for a local calendar date. */
export const dayTitle = (day: string) => longDay.format(new Date(`${day}T12:00:00Z`));

/** The forecast hours that fall on `day`, local midnight to midnight. */
export const hoursOn = (hours: ForecastHour[], day: string) =>
  hours.filter((h) => localDate(h.valid_at) === day);

/** Whether the hourly forecast covers enough of `day` to chart it (at least 6 hours). */
export const chartable = (hours: ForecastHour[]) => hours.length >= 6;

/** The tide highs and lows on `day`, in time order. */
export const tidesOn = (extremes: TideEvent[], day: string) =>
  extremes
    .filter((e) => localDate(e.time) === day)
    .sort((a, b) => Date.parse(a.time) - Date.parse(b.time));

/** The almanac entry for `day`, if the almanac reaches it. */
export const almanacOn = (days: SkyDay[], day: string) => days.find((d) => d.date === day);

/** The index a step from `index` lands on, clamped to the week. */
export const stepDay = (index: number, by: number, count: number) =>
  count <= 0 ? 0 : Math.min(count - 1, Math.max(0, index + by));

/**
 * The day step for a swipe: +1 (next day) for a leftward swipe, -1 for a rightward one, and 0
 * unless it travelled at least `min` px and mostly sideways.
 */
export function swipeStep(dx: number, dy: number, min = 60): -1 | 0 | 1 {
  if (Math.abs(dx) < min || Math.abs(dx) < 2 * Math.abs(dy)) return 0;
  return dx < 0 ? 1 : -1;
}
