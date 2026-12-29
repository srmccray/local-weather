/** Read models with ECMWF picked for temperature (TASK-0120): NWS runs 3 °C warmer. */
import { everything } from "./models";

const pick = {
  variable: "temperature",
  source: "open-meteo",
  model: "ecmwf_ifs025",
  bias_c: 0.5,
  reason: "best over the last 90 days",
  fallback: false,
};
const rainNws = {
  variable: "rain_chance",
  source: "nws",
  model: "gridpoint",
  bias_c: 0,
  reason: "3 of 14 days scored",
  fallback: true,
};

type Hour = { temperature_c: number; precip_probability_pct: number };
type Day = {
  temperature_min_c: number;
  temperature_max_c: number;
  precip_probability_max_pct: number;
};
type Doc<T> = Record<string, unknown> & { hours?: T[]; days?: T[] };

/** `everything(duskAgo)` with the blend in `hourly.json`, `daily.json` and the scores. */
export function blended(duskAgo: number) {
  const models = everything(duskAgo);
  const hourly = models["hourly.json"] as Doc<Hour>;
  const daily = models["daily.json"] as unknown as Doc<Day>;
  const selection = [
    { ...pick, filled_hours: 0, stale: false },
    { ...rainNws, filled_hours: 0, stale: false },
  ];
  return {
    ...models,
    "hourly.json": {
      ...hourly,
      selection,
      hours: (hourly.hours ?? []).map((h) => ({
        ...h,
        temperature_nws_c: h.temperature_c + 3,
        precip_probability_nws_pct: h.precip_probability_pct,
      })),
    },
    "daily.json": {
      ...daily,
      selection,
      days: (daily.days ?? []).map((d) => ({
        ...d,
        temperature_min_nws_c: d.temperature_min_c + 3,
        temperature_max_nws_c: d.temperature_max_c + 3,
        precip_probability_max_nws_pct: d.precip_probability_max_pct,
      })),
    },
    "verification.json": {
      ...(models["verification.json"] as Record<string, unknown>),
      selection: [pick, rainNws],
    },
  };
}
