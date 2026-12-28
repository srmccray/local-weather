import type { TemperatureScore, Verification } from "../api/readModels";

const t = (
  source: string,
  model: string,
  lead_h: number,
  mae_c: number,
  bias_c: number,
  rank: number | null,
  n = 80,
): TemperatureScore => ({ source, model, lead_h, mae_c, bias_c, n, rank, pending: rank === null });

/** A verification.json with ECMWF best at 24 h (1.1°F, 0.4°F warm). */
export function rankedVerification(): Verification {
  return {
    computed_at: "2027-03-26T11:30:00Z",
    window: { start: "2026-12-26T00:00:00Z", end: "2027-03-26T00:00:00Z", days_with_pairs: 88 },
    stations: ["KPAE", "KNUW"],
    min_pairs: 24,
    temperature: [
      t("open-meteo", "ecmwf_ifs025", 24, 0.61, 0.22, 1),
      t("open-meteo", "ecmwf_ifs025", 48, 0.9, 0.1, 2),
      t("open-meteo", "ecmwf_ifs025", 72, 1.2, -0.3, 1),
      t("nws", "gridpoint", 24, 0.8, -0.5, 2),
      t("nws", "gridpoint", 48, 0.85, -0.4, 1),
      t("nws", "gridpoint", 72, 1.4, -0.6, 2),
      t("open-meteo", "gfs_hrrr", 24, 1.5, 0, null, 10),
    ],
    rain: [
      {
        source: "nws",
        model: "gridpoint",
        lead_h: 24,
        brier: 0.11,
        skill: 0.18,
        n: 80,
        wet: 20,
        rank: 1,
        pending: false,
      },
      {
        source: "open-meteo",
        model: "best_match",
        lead_h: 24,
        brier: 0.2,
        skill: -0.05,
        n: 80,
        wet: 20,
        rank: 2,
        pending: false,
      },
    ],
    rain_not_scored: [{ source: "open-meteo", model: "gfs_hrrr" }],
    rain_skipped_hours: 0,
  };
}

/** Only pending rows after 12 days. */
export function pendingVerification(): Verification {
  return {
    ...rankedVerification(),
    window: { start: "2026-12-14T00:00:00Z", end: "2026-12-26T00:00:00Z", days_with_pairs: 12 },
    temperature: [t("nws", "gridpoint", 24, 0.8, -0.5, null, 10)],
    rain: [],
  };
}
