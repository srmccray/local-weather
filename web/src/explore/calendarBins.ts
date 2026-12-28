/** Colour bins for the explorer's calendar (TASK-0078). */
export const TEMP_BINS = 7;
export const WATER_BINS = 5;

export function isWater(variable: string): boolean {
  return variable.includes("precip") || variable.includes("snow");
}

/**
 * The bin for ``v``: for rain and snow, 0 for none then 4 equal steps up to the year's
 * maximum; for everything else, 7 equal steps between the year's minimum and maximum.
 */
export function bin(v: number, lo: number, hi: number, water: boolean): number {
  if (water) {
    if (v <= 0) return 0;
    if (hi <= 0) return 1;
    return Math.min(WATER_BINS - 1, 1 + Math.floor((v / hi) * (WATER_BINS - 1) - 1e-9));
  }
  if (hi <= lo) return Math.floor(TEMP_BINS / 2);
  return Math.min(TEMP_BINS - 1, Math.floor(((v - lo) / (hi - lo)) * TEMP_BINS));
}

/** Every date of ``year`` as YYYY-MM-DD. */
export function yearDates(year: number): string[] {
  const out: string[] = [];
  for (let t = Date.UTC(year, 0, 1); t < Date.UTC(year + 1, 0, 1); t += 86_400_000) {
    out.push(new Date(t).toISOString().slice(0, 10));
  }
  return out;
}

/** The year a view's range shows: a custom range's start year, else the latest year. */
export function yearOf(range: string | { from: string; to: string }, latest: number): number {
  return typeof range === "string" ? latest : Number(range.from.slice(0, 4));
}
