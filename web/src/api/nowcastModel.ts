/** nowcast.json (TASK-0088, ADR-0030): the next 2 hours of rain at the town point. */
export type NowcastSlot = { start: string; rate_mmh: number | null };

export type Nowcast = {
  kind: "dry" | "showers" | "rain";
  start: string | null;
  end: string | null;
  intensity: "light" | "moderate" | "heavy" | null;
  precip: "rain" | "snow" | null;
  confidence: "high" | "low";
  models: string[];
  alert: string | null;
  horizon: string | null;
  slots: NowcastSlot[];
};
