/** The nowcast sentence (TASK-0089). Pure; times are in the site's zone. */
import type { Nowcast } from "../api/readModels";
import { SITE_TZ } from "../lib/time";

/** Older than this, the strip is hidden (ADR-0030 §7). */
export const STALE_MS = 45 * 60_000;
const clock = new Intl.DateTimeFormat("en-US", {
  hour: "numeric",
  minute: "2-digit",
  timeZone: SITE_TZ,
});

const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

/** Minutes until `iso`, rounded to 5 and at least 5. */
export function minutesUntil(iso: string, now: Date): number {
  const minutes = (Date.parse(iso) - now.getTime()) / 60_000;
  return Math.max(5, Math.round(minutes / 5) * 5);
}

/** Within 2.5 minutes counts as now. */
const started = (iso: string, now: Date) => Date.parse(iso) - now.getTime() <= 150_000;

export function nowcastText(n: Nowcast, now: Date): string {
  const unsure = n.confidence === "low" ? " (low confidence)" : "";
  if (n.kind === "dry") {
    return n.alert
      ? `No rain shown in the next 2 hours; a ${n.alert} is in effect`
      : "No rain in the next 2 hours";
  }
  if (n.kind === "showers" || !n.start) return `Showers possible in the next 2 hours${unsure}`;
  const what = `${cap(n.intensity ?? "light")} ${n.precip ?? "rain"}`;
  const when = started(n.start, now)
    ? `${what} now`
    : `${what} starting in about ${minutesUntil(n.start, now)} min`;
  const until = n.end
    ? `, easing by ${clock.format(new Date(n.end))}`
    : n.horizon
      ? `, continuing past ${clock.format(new Date(n.horizon))}`
      : "";
  return `${when}${until}${unsure}`;
}

/** What the live region announces on: a change of kind or start, not every refresh. */
export const announceKey = (n: Nowcast) => `${n.kind}|${n.start ?? ""}|${n.alert ?? ""}`;

export function isStale(generatedAt: string | undefined, now: Date): boolean {
  return !generatedAt || now.getTime() - Date.parse(generatedAt) > STALE_MS;
}

/** A bar's height, 0 to 1: square-root scaled so light rain still shows; heavy fills it. */
export const barScale = (rate: number | null) =>
  rate === null || rate <= 0 ? 0 : Math.min(1, Math.sqrt(rate / 7.6));
