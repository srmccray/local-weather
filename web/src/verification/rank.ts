import type { RainScore, TemperatureScore } from "../api/readModels";
import type { UnitSystem } from "../lib/units";

/** The window the scores aim for (TASK-0057). */
export const WINDOW_DAYS = 90;
export const LEADS = [24, 48, 72] as const;

const NAMES: Record<string, string> = {
  "nws/gridpoint": "NWS",
  "open-meteo/best_match": "Open-Meteo best match",
  "open-meteo/ecmwf_ifs025": "ECMWF",
  "open-meteo/gfs_hrrr": "GFS/HRRR",
  "open-meteo/gem_hrdps_continental": "GEM HRDPS",
};

type Scored = Pick<TemperatureScore, "source" | "model">;

/** "ECMWF", "NWS", or "source model" for anything new. */
export function sourceName(row: Scored): string {
  return NAMES[`${row.source}/${row.model}`] ?? `${row.source} ${row.model}`;
}

const key = (row: Scored) => `${row.source}/${row.model}`;

/** The lowest MAE at ``lead`` among rows that are not pending; ties go to the name. */
export function best(rows: TemperatureScore[], lead: number): TemperatureScore | null {
  let top: TemperatureScore | null = null;
  for (const row of rows) {
    if (row.lead_h !== lead || row.pending) continue;
    if (top === null || row.mae_c < top.mae_c || (row.mae_c === top.mae_c && key(row) < key(top))) {
      top = row;
    }
  }
  return top;
}

/** A temperature difference to one decimal, without a sign: "1.1°F", "0.6°C". */
export function errorText(c: number, units: UnitSystem): string {
  const value = Math.abs(units === "US" ? c * 1.8 : c);
  return `${value.toFixed(1)}°${units === "US" ? "F" : "C"}`;
}

/** "runs 0.4°F warm", "runs 0.2°C cool", or "no lean" when it rounds to zero. */
export function biasText(c: number, units: UnitSystem): string {
  const shown = errorText(c, units);
  if (shown.startsWith("0.0")) return "no lean";
  return `runs ${shown} ${c > 0 ? "warm" : "cool"}`;
}

/** "Scoring needs more data: 12 of about 90 days so far". */
export function pendingText(days: number): string {
  return `Scoring needs more data: ${days} of about ${WINDOW_DAYS} days so far`;
}

/** The card's headline sentence. */
export function headline(rows: TemperatureScore[], days: number, units: UnitSystem): string {
  const top = best(rows, 24);
  if (!top) return pendingText(days);
  return `Best at 24 h: ${sourceName(top)}, off by ${errorText(top.mae_c, units)} on average (${biasText(top.bias_c, units)})`;
}

/** The arrow and words for a bias: ▲ warm, ▼ cool, or none. */
export function biasMark(c: number, units: UnitSystem): { arrow: string; label: string } {
  const text = biasText(c, units);
  if (text === "no lean") return { arrow: "", label: text };
  return { arrow: c > 0 ? "▲" : "▼", label: text };
}

/** "18% better than the usual chance", "5% worse than…", "no better than…", or pending. */
export function skillText(row: RainScore): string {
  if (row.pending || row.skill === null) return `needs more rain (${row.wet} wet hours)`;
  const pct = Math.round(row.skill * 100);
  if (pct === 0) return "no better than the usual chance";
  return `${Math.abs(pct)}% ${pct > 0 ? "better" : "worse"} than the usual chance`;
}

/** Sources by name, each once, in the order of their best 24 h rank, then alphabetically. */
export function sources(rows: TemperatureScore[]): Scored[] {
  const seen = new Map<string, Scored & { order: number }>();
  for (const row of rows) {
    const rank = row.lead_h === 24 && row.rank !== null ? row.rank : Number.POSITIVE_INFINITY;
    const prior = seen.get(key(row));
    if (!prior || rank < prior.order)
      seen.set(key(row), { source: row.source, model: row.model, order: rank });
  }
  return [...seen.values()]
    .sort((a, b) => a.order - b.order || sourceName(a).localeCompare(sourceName(b)))
    .map(({ source, model }) => ({ source, model }));
}
