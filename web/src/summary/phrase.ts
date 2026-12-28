/**
 * The hero's sentence from `now.json` clauses (TASK-0064). Pure. The server picks and orders
 * the clauses; this only words them, in the owner's units and the site's zone.
 */
import type { SummaryClause } from "../api/readModels";
import { SITE_TZ } from "../lib/time";
import { speed, temperature, type UnitSystem } from "../lib/units";

const parts = new Intl.DateTimeFormat("en-CA", {
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "numeric",
  hourCycle: "h23",
  timeZone: SITE_TZ,
});
const hourOnly = new Intl.DateTimeFormat("en-US", { hour: "numeric", timeZone: SITE_TZ });
const clock = new Intl.DateTimeFormat("en-US", {
  hour: "numeric",
  minute: "2-digit",
  timeZone: SITE_TZ,
});

function local(t: Date): { day: string; hour: number } {
  const p = Object.fromEntries(parts.formatToParts(t).map((x) => [x.type, x.value]));
  return { day: `${p.year}-${p.month}-${p.day}`, hour: Number(p.hour) };
}

/** Whole local days from `now` to `t` (0 today, 1 tomorrow). */
function dayOffset(t: Date, now: Date): number {
  const a = Date.parse(local(now).day);
  const b = Date.parse(local(t).day);
  return Math.round((b - a) / 86_400_000);
}

/** Rounded to the hour: "about 11 PM", "tomorrow morning", "about 2 PM tomorrow". */
export function when(iso: string, now: Date): string {
  const t = new Date(Date.parse(iso) + 30 * 60_000);
  const rounded = new Date(Math.floor(t.getTime() / 3_600_000) * 3_600_000);
  if (Date.parse(iso) - now.getTime() < 30 * 60_000) return "now";
  const days = dayOffset(rounded, now);
  const { hour } = local(rounded);
  const label = `about ${hourOnly.format(rounded)}`;
  if (days <= 0) return label;
  if (days === 1 && hour >= 6 && hour < 12) return "tomorrow morning";
  if (days === 1) return `${label} tomorrow`;
  return `${label} on ${new Intl.DateTimeFormat("en-US", { weekday: "long", timeZone: SITE_TZ }).format(rounded)}`;
}

/** An exact clock time, for tides: "7:48 PM", "7:48 AM tomorrow". */
export function clockWhen(iso: string, now: Date): string {
  const t = new Date(iso);
  return dayOffset(t, now) === 1 ? `${clock.format(t)} tomorrow` : clock.format(t);
}

const num = (v: SummaryClause["value"]) => (typeof v === "number" ? v : null);

function until(c: SummaryClause, now: Date): string {
  if (!c.until) return " in effect";
  const t = new Date(c.until);
  const days = dayOffset(t, now);
  return ` until ${clock.format(t)}${days === 1 ? " tomorrow" : days > 1 ? ` ${new Intl.DateTimeFormat("en-US", { weekday: "long", timeZone: SITE_TZ }).format(t)}` : ""}`;
}

const FROST_LEAD: Record<string, string> = {
  light: "Frost likely",
  hard: "Hard freeze",
  killing: "Killing freeze",
};

/** "Frost likely after 2 AM (low 31°F, clear and calm)" (TASK-0081). */
export function frostText(c: SummaryClause, units: UnitSystem, now: Date): string | null {
  const lead = FROST_LEAD[String(c.value)];
  if (!lead) return null;
  const at =
    c.at && Date.parse(c.at) - now.getTime() >= 30 * 60_000
      ? ` after ${hourOnly.format(new Date(c.at))}`
      : " now";
  const d = c.detail;
  const notes = [
    d && d.low_c !== null ? `low ${temperature(d.low_c, units)}` : null,
    d?.clear_calm ? "clear and calm" : null,
    d && !d.white ? "dry air, so little visible frost" : null,
  ].filter(Boolean);
  return `${lead}${at}${notes.length ? ` (${notes.join(", ")})` : ""}`;
}

function clause(c: SummaryClause, units: UnitSystem, now: Date): string | null {
  switch (c.kind) {
    case "warning":
    case "coastal_flood":
      return `${String(c.value ?? "Alert")}${until(c, now)}`;
    case "rain_start":
      return c.at && when(c.at, now) !== "now"
        ? `Rain from ${when(c.at, now)}`
        : "Rain starting now";
    case "rain_end":
      if (!c.at) return "Rain through tomorrow";
      return when(c.at, now) === "now" ? "Rain easing now" : `Rain easing by ${when(c.at, now)}`;
    case "rain_peak":
      return c.at ? `heaviest ${when(c.at, now)}` : null;
    case "dry":
      return "Dry and calm through tomorrow";
    case "gust":
      return `Gusts to ${speed(num(c.value), units)}${c.at ? ` ${when(c.at, now)}` : ""}`;
    case "frost":
      return frostText(c, units, now);
    case "freeze":
      return `Freezing, ${temperature(num(c.value), units)}${c.at ? ` ${when(c.at, now)}` : ""}`;
    case "swing": {
      const d = num(c.value);
      if (d === null) return null;
      const v = Math.round(units === "US" ? d * 1.8 : d);
      return `A ${v}°${units === "US" ? "F" : "C"} swing in temperature`;
    }
    case "king_tide":
      return c.at ? `King tide at ${clockWhen(c.at, now)}` : null;
    default:
      return null;
  }
}

/** The sentence: each clause its own sentence, with a rain peak joined to its rain clause. */
export function phrase(clauses: SummaryClause[], units: UnitSystem, now: Date): string {
  const out: string[] = [];
  for (const c of clauses) {
    const text = clause(c, units, now);
    if (!text) continue;
    if (c.kind === "rain_peak" && out.length && /^Rain/.test(out[out.length - 1])) {
      out[out.length - 1] += `, ${text}`;
    } else out.push(text[0].toUpperCase() + text.slice(1));
  }
  return out.map((s) => `${s}.`).join(" ");
}
