/**
 * How alerts look and stack (TASK-0071): a severity style from the event name (falling back to
 * the NWS severity), the banner order, the "until" phrase and which alerts are new since the
 * last visit. All pure; the seen set is stored by `lib/seenAlerts.ts`.
 */
import type { Alert } from "../api/readModels";
import { SITE_TZ } from "./time";
import { significance } from "./outlook";

export type Severity = "warning" | "watch" | "advisory";

const ORDER: Record<Severity, number> = { warning: 0, watch: 1, advisory: 2 };

/** Warning, Watch, or Advisory (which also covers statements), by event name, else NWS severity. */
export function severityOf(alert: Pick<Alert, "event" | "severity">): Severity {
  const sig = significance(alert);
  if (sig === "warning" || sig === "watch") return sig;
  if (sig === "advisory") return "advisory";
  const nws = alert.severity.trim().toLowerCase();
  if (nws === "extreme" || nws === "severe") return "warning";
  return "advisory";
}

const onsetMs = (a: Pick<Alert, "onset" | "sent">) => {
  const t = Date.parse(a.onset ?? a.sent ?? "");
  return Number.isNaN(t) ? Infinity : t;
};

/** Warnings, then watches, then advisories; within each, by onset (missing onsets last). */
export function rankAlerts<T extends Pick<Alert, "event" | "severity" | "onset" | "sent">>(
  alerts: T[],
): T[] {
  return alerts
    .map((a, i) => ({ a, i }))
    .sort(
      (x, y) =>
        ORDER[severityOf(x.a)] - ORDER[severityOf(y.a)] || onsetMs(x.a) - onsetMs(y.a) || x.i - y.i,
    )
    .map(({ a }) => a);
}

const clock = new Intl.DateTimeFormat("en-US", {
  hour: "numeric",
  minute: "2-digit",
  timeZone: SITE_TZ,
});
const weekday = new Intl.DateTimeFormat("en-US", { weekday: "long", timeZone: SITE_TZ });
const dateKey = new Intl.DateTimeFormat("en-CA", { timeZone: SITE_TZ });

/** "6 PM" on the hour, else "6:30 PM", in the site's zone. */
export const alertClock = (at: Date) => clock.format(at).replace(":00", "");

/**
 * "until 6 PM", "until 6:30 PM tomorrow" or "until Saturday 6 PM", from `ends`, else `expires`;
 * null when neither is set or the time has passed.
 */
export function untilText(alert: Pick<Alert, "ends" | "expires">, now: Date): string | null {
  const end = alert.ends ?? alert.expires;
  const ms = end ? Date.parse(end) : NaN;
  if (Number.isNaN(ms) || ms <= now.getTime()) return null;
  const at = new Date(ms);
  const days = Math.round(
    (Date.parse(dateKey.format(at)) - Date.parse(dateKey.format(now))) / 86_400_000,
  );
  if (days <= 0) return `until ${alertClock(at)}`;
  if (days === 1) return `until ${alertClock(at)} tomorrow`;
  return `until ${weekday.format(at)} ${alertClock(at)}`;
}

/** The ids not in `seen`, in the given order. */
export const unseenIds = (alerts: Pick<Alert, "id">[], seen: Set<string>) =>
  alerts.map((a) => a.id).filter((id) => !seen.has(id));

/**
 * The banner's place line (TASK-0098): the first NWS area, and how many more. The headline
 * repeats the event, its dates and the office, so it stays in the dialog.
 */
export function bannerArea(area: string): string {
  const areas = area
    .split(";")
    .map((a) => a.trim())
    .filter(Boolean);
  if (areas.length === 0) return "";
  return areas.length === 1 ? areas[0] : `${areas[0]} and ${areas.length - 1} more`;
}
