/** Day and night theme (TASK-0022): under `System`, night between civil dusk and dawn. */
import type { SkyDay } from "../api/readModels";
import { readPref, writePref } from "./storage";

export type ThemeChoice = "System" | "Day" | "Night";
export type Theme = "day" | "night";

const KEY = "lw.theme";
const DAY_MS = 86_400_000;

export function loadTheme(storage?: Storage): ThemeChoice {
  const v = readPref(KEY, storage);
  return v === "Day" || v === "Night" ? v : "System";
}

export function saveTheme(choice: ThemeChoice, storage?: Storage): void {
  writePref(KEY, choice, storage);
}

/** Whether ``now`` is in civil daylight by the almanac; ``null`` outside its range. */
export function skyTheme(now: Date, days: SkyDay[]): Theme | null {
  const spans = days
    .filter((d) => d.sun.civil_dawn && d.sun.civil_dusk)
    .map((d) => [Date.parse(d.sun.civil_dawn!), Date.parse(d.sun.civil_dusk!)] as const);
  if (spans.length === 0) return null;
  const t = now.getTime();
  if (spans.some(([dawn, dusk]) => dawn <= t && t < dusk)) return "day";
  const first = spans[0][0] - DAY_MS;
  const last = spans[spans.length - 1][1] + DAY_MS;
  return first <= t && t < last ? "night" : null;
}

/** The theme to apply: an explicit choice wins; ``null`` leaves the OS preference. */
export function resolveTheme(choice: ThemeChoice, now: Date, days: SkyDay[] | null): Theme | null {
  if (choice === "Day") return "day";
  if (choice === "Night") return "night";
  return days ? skyTheme(now, days) : null;
}
