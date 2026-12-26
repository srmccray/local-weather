/** Which alert ids this device has already shown (TASK-0071), for the one-time attention pulse. */
import { readPref, writePref } from "./storage";

export const SEEN_KEY = "lw-seen-alerts";
const MAX = 50;

export function loadSeen(storage?: Storage): Set<string> {
  try {
    const v = JSON.parse(readPref(SEEN_KEY, storage) ?? "[]");
    return new Set(Array.isArray(v) ? v.filter((x): x is string => typeof x === "string") : []);
  } catch {
    return new Set();
  }
}

/** Remember the currently active ids; older ones drop off so the list stays small. */
export function saveSeen(ids: string[], storage?: Storage): void {
  writePref(SEEN_KEY, JSON.stringify(ids.slice(0, MAX)), storage);
}
