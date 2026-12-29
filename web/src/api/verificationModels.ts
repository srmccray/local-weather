/** The nightly forecast scores in `verification.json` (TASK-0057, TASK-0058, TASK-0118). */

/** One source and model at one lead: MAE and bias in °C (TASK-0057). */
export type TemperatureScore = {
  source: string;
  model: string;
  lead_h: number;
  mae_c: number;
  bias_c: number;
  n: number;
  rank: number | null;
  pending: boolean;
};

/** Brier score and skill against the usual chance (TASK-0058). */
export type RainScore = {
  source: string;
  model: string;
  lead_h: number;
  brier: number;
  skill: number | null;
  n: number;
  wet: number;
  rank: number | null;
  pending: boolean;
};

export type Verification = {
  computed_at: string;
  window: { start: string; end: string; days_with_pairs: number };
  stations: string[];
  min_pairs: number;
  temperature: TemperatureScore[];
  rain: RainScore[];
  rain_not_scored: { source: string; model: string }[];
  rain_skipped_hours: number;
  /** The source chosen per variable (TASK-0118); absent in older documents. */
  selection?: SelectionScore[];
};

/** A nightly pick, as stored (TASK-0118, ADR-0035). */
export type SelectionScore = {
  variable: "temperature" | "rain_chance";
  source: string;
  model: string;
  bias_c: number;
  reason: string;
  fallback: boolean;
};
