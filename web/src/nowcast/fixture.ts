import type { Nowcast } from "../api/readModels";

/** Light rain from 15 to 75 minutes after `now`, both models agreeing. */
export function nowcastFixture(now: number = Date.now(), over: Partial<Nowcast> = {}): Nowcast {
  const slot = 15 * 60_000;
  const first = Math.floor(now / slot) * slot;
  const at = (k: number) => new Date(first + k * slot).toISOString();
  const rates = [0, 1.2, 1.6, 2.0, 1.2, 0, 0, 0];
  return {
    kind: "rain",
    start: new Date(now + 15 * 60_000).toISOString(),
    end: new Date(now + 75 * 60_000).toISOString(),
    intensity: "light",
    precip: "rain",
    confidence: "high",
    models: ["ncep_rrfs_conus", "gfs_hrrr"],
    alert: null,
    horizon: at(8),
    slots: rates.map((rate_mmh, k) => ({ start: at(k), rate_mmh })),
    ...over,
  };
}
