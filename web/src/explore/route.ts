import { useCallback, useEffect, useState } from "react";

/**
 * The explorer's view, held in the URL hash (TASK-0076, ADR-0028):
 * `#/explore?v=temperature_c&s=KPAE,KNUW&r=7d&view=series`, or `from` and `to` dates for a
 * custom range, and `b=0.25-0.75` for the brushed window as fractions of the range.
 */
export const PREFIX = "#/explore";
export const PRESETS = ["24h", "7d", "30d", "1y", "all"] as const;
export const VIEWS = ["series", "coverage", "calendar", "wind"] as const;
export const MAX_STATIONS = 4;

export type Preset = (typeof PRESETS)[number];
export type ViewName = (typeof VIEWS)[number];

export type View = {
  variable: string;
  stations: string[];
  /** A preset range, or a custom range of `YYYY-MM-DD` dates (inclusive). */
  range: Preset | { from: string; to: string };
  brush: [number, number] | null;
  view: ViewName;
};

export const DEFAULT_VIEW: View = {
  variable: "temperature_c",
  stations: [],
  range: "7d",
  brush: null,
  view: "series",
};

const VARIABLE = /^[a-z][a-z_]*(\.[a-z_]+)?$/;
const STATION = /^[A-Za-z0-9][A-Za-z0-9-]{0,39}$/;
const DATE = /^\d{4}-\d{2}-\d{2}$/;

export function isExplore(hash: string): boolean {
  return hash === PREFIX || hash.startsWith(`${PREFIX}?`);
}

function validDate(s: string | null): s is string {
  if (!s || !DATE.test(s)) return false;
  const d = new Date(`${s}T00:00:00Z`);
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === s;
}

function parseBrush(s: string | null): [number, number] | null {
  const m = s?.match(/^(\d*\.?\d+)-(\d*\.?\d+)$/);
  if (!m) return null;
  const a = Number(m[1]);
  const b = Number(m[2]);
  return a >= 0 && b <= 1 && a < b ? [a, b] : null;
}

/** The view in ``hash``, or ``null`` when the hash is not an explorer URL. Bad parts fall back. */
export function parseView(hash: string): View | null {
  if (!isExplore(hash)) return null;
  const q = new URLSearchParams(hash.slice(PREFIX.length + 1));
  const variable = q.get("v") ?? "";
  const stations = [...new Set((q.get("s") ?? "").split(",").filter((s) => STATION.test(s)))].slice(
    0,
    MAX_STATIONS,
  );
  const from = q.get("from");
  const to = q.get("to");
  const preset = q.get("r");
  const range: View["range"] =
    validDate(from) && validDate(to) && from <= to
      ? { from, to }
      : PRESETS.includes(preset as Preset)
        ? (preset as Preset)
        : DEFAULT_VIEW.range;
  const view = q.get("view");
  return {
    variable: VARIABLE.test(variable) ? variable : DEFAULT_VIEW.variable,
    stations,
    range,
    brush: parseBrush(q.get("b")),
    view: VIEWS.includes(view as ViewName) ? (view as ViewName) : DEFAULT_VIEW.view,
  };
}

const fraction = (n: number) => String(Math.round(n * 10_000) / 10_000);

export function formatView(view: View): string {
  const q = new URLSearchParams();
  q.set("v", view.variable);
  if (view.stations.length) q.set("s", view.stations.slice(0, MAX_STATIONS).join(","));
  if (typeof view.range === "string") q.set("r", view.range);
  else {
    q.set("from", view.range.from);
    q.set("to", view.range.to);
  }
  if (view.brush) q.set("b", `${fraction(view.brush[0])}-${fraction(view.brush[1])}`);
  if (view.view !== DEFAULT_VIEW.view) q.set("view", view.view);
  return `${PREFIX}?${q.toString().replaceAll("%2C", ",")}`;
}

const DAY = 86_400_000;
const PRESET_MS: Record<Exclude<Preset, "all">, number> = {
  "24h": DAY,
  "7d": 7 * DAY,
  "30d": 30 * DAY,
  "1y": 365 * DAY,
};

/** The range as instants: presets end at ``now``; custom ranges cover whole UTC days. */
export function rangeOf(
  range: View["range"],
  now: Date,
  earliest: Date | null,
): { from: Date; to: Date } {
  if (typeof range !== "string") {
    return {
      from: new Date(`${range.from}T00:00:00Z`),
      to: new Date(new Date(`${range.to}T00:00:00Z`).getTime() + DAY - 1000),
    };
  }
  if (range === "all") return { from: earliest ?? new Date(now.getTime() - 365 * DAY), to: now };
  return { from: new Date(now.getTime() - PRESET_MS[range]), to: now };
}

function currentHash(): string {
  return typeof window === "undefined" ? "" : window.location.hash;
}

/** Whether the URL is on the explorer, kept in step with `hashchange`. */
export function useIsExplore(): boolean {
  const [on, setOn] = useState(() => isExplore(currentHash()));
  useEffect(() => {
    const sync = () => setOn(isExplore(currentHash()));
    window.addEventListener("hashchange", sync);
    return () => window.removeEventListener("hashchange", sync);
  }, []);
  return on;
}

/** The explorer's view and a setter that rewrites the URL in place (no history entry). */
export function useHashView(): [View, (next: View) => void] {
  const [view, setView] = useState<View>(() => parseView(currentHash()) ?? DEFAULT_VIEW);
  useEffect(() => {
    const sync = () => {
      const parsed = parseView(currentHash());
      if (parsed) setView(parsed);
    };
    window.addEventListener("hashchange", sync);
    return () => window.removeEventListener("hashchange", sync);
  }, []);
  const update = useCallback((next: View) => {
    setView(next);
    window.history.replaceState(window.history.state, "", formatView(next));
  }, []);
  return [view, update];
}
