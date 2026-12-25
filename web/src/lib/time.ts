/** Clock times and durations for the dashboard. Times show in the site's zone. */

export const SITE_TZ = "America/Los_Angeles";

const clock = new Intl.DateTimeFormat("en-US", {
  hour: "numeric",
  minute: "2-digit",
  timeZone: SITE_TZ,
});
const dayDate = new Intl.DateTimeFormat("en-US", {
  weekday: "short",
  month: "short",
  day: "numeric",
  timeZone: SITE_TZ,
});

export const clockTime = (iso: string | null) => (iso ? clock.format(new Date(iso)) : "—");
export const shortDate = (iso: string) => dayDate.format(new Date(iso));

/** "9h 4m" */
export function duration(seconds: number | null): string {
  if (seconds === null) return "—";
  const minutes = Math.round(seconds / 60);
  return `${Math.floor(minutes / 60)}h ${minutes % 60}m`;
}

/** "+1m 12s", "−34s" */
export function change(seconds: number | null): string {
  if (seconds === null) return "—";
  const sign = seconds > 0 ? "+" : seconds < 0 ? "−" : "±";
  const abs = Math.abs(seconds);
  const m = Math.floor(abs / 60);
  return m > 0 ? `${sign}${m}m ${abs % 60}s` : `${sign}${abs}s`;
}
