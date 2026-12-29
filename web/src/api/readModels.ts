/**
 * Static dashboard read models under /data/ (TASK-0031), published by the collector.
 *
 * Hand-written from `ingestion.read_models` (schema 1). They come from the edge, so a
 * page view never reaches the API or wakes the database. They sit behind the sign-in
 * gate: a 401 goes through apiFetch, which refreshes once (re-minting the site cookie)
 * and otherwise triggers the session-lost redirect (TASK-0040).
 */
import type { Tonight } from "../sky/tonight";
import type { Garden, Planner } from "./gardenModels";
import type { Nowcast } from "./nowcastModel";
import type { Verification } from "./verificationModels";
import type { SelectionEntry } from "../forecast/selection";
import { apiFetch } from "./session";

export type { Garden, Planner, PlannerActivity, PlannerWindow } from "./gardenModels";
export type { Nowcast, NowcastSlot } from "./nowcastModel";
export type {
  RainScore,
  SelectionScore,
  TemperatureScore,
  Verification,
} from "./verificationModels";

export type SourceFreshness = {
  source: string;
  status: "fresh" | "stale" | "never";
  last_success_at: string | null;
  newest_observed_at: string | null;
};

type Envelope = {
  schema: 1;
  generated_at: string;
  /** Always the town point, never the home (ADR-0026). */
  location: { label: string; latitude: number; longitude: number };
  sources: SourceFreshness[];
};

export type Observation = {
  source: string;
  station: string;
  observed_at: string;
  temperature_c: number | null;
  dewpoint_c: number | null;
  humidity_pct: number | null;
  wind_speed_ms: number | null;
  wind_gust_ms: number | null;
  wind_dir_deg: number | null;
  pressure_hpa: number | null;
  sea_level_pressure_hpa: number | null;
  visibility_m: number | null;
  precip_last_hour_mm: number | null;
  description: string | null;
  qc: Record<string, string>;
  revision: number;
};

export type TodaySummary = {
  high_c: number | null;
  low_c: number | null;
  precip_mm: number | null;
  pressure_tendency_hpa: number | null;
  pressure_trend: "rising" | "falling" | "steady" | null;
};

export type SkySpan = { start: string; end: string };

/** One day of `almanac.json` (TASK-0022): computed at the town point; times are UTC. */
export type SkyDay = {
  date: string;
  sun: {
    civil_dawn: string | null;
    sunrise: string | null;
    solar_noon: string;
    sunset: string | null;
    civil_dusk: string | null;
    /** Sun 18° down (TASK-0123); null when it never gets that dark. Absent in old files. */
    astronomical_dawn?: string | null;
    astronomical_dusk?: string | null;
    golden_morning: SkySpan | null;
    golden_evening: SkySpan | null;
    day_length_s: number | null;
    day_length_change_s: number | null;
  };
  moon: {
    name: string;
    illumination: number;
    age_days: number;
    /** The first rise and set in the local day (TASK-0123); null when there is none. */
    moonrise?: string | null;
    moonset?: string | null;
  };
};

export type MoonPhases = { new: string; first_quarter: string; full: string; last_quarter: string };

export type ForecastHour = {
  valid_at: string;
  temperature_c: number | null;
  dewpoint_c: number | null;
  humidity_pct: number | null;
  wind_speed_ms: number | null;
  wind_gust_ms: number | null;
  wind_dir_deg: number | null;
  precip_probability_pct: number | null;
  precip_mm: number | null;
  sky_cover_pct: number | null;
  /** NWS's own values beside the blend (TASK-0119); absent in older documents. */
  temperature_nws_c?: number | null;
  precip_probability_nws_pct?: number | null;
};

/** An NWS 12-hour narrative attached to a day (TASK-0019). */
export type DayPart = {
  name: string;
  short: string;
  detailed: string;
  icon: WeatherIconName;
  pop: number | null;
};

export type WeatherIconName =
  | "clear"
  | "partly"
  | "cloudy"
  | "drizzle"
  | "rain"
  | "heavy-rain"
  | "showers"
  | "sleet"
  | "snow"
  | "fog"
  | "wind"
  | "thunder";

/** One clause of the hero's sentence (TASK-0064); times are UTC ISO strings. */
export type SummaryClause = {
  kind:
    | "warning"
    | "coastal_flood"
    | "rain_start"
    | "rain_end"
    | "rain_peak"
    | "dry"
    | "gust"
    | "frost"
    | "freeze"
    | "swing"
    | "king_tide";
  at: string | null;
  value: number | string | null;
  until: string | null;
  /** Frost only (TASK-0081): its level, the night's low and the start hour's conditions. */
  detail?: FrostDetail;
};

export type FrostLevel = "none" | "light" | "hard" | "killing";
export type FrostDetail = {
  level: FrostLevel;
  low_c: number | null;
  clear_calm: boolean;
  white: boolean;
};

/** Tonight's frost risk in `now.json` (TASK-0081); `null` without a forecast. */
export type FrostTonight = FrostDetail & {
  start: string | null;
  night_start: string;
  night_end: string;
};

export type ForecastDay = {
  day: string;
  temperature_min_c: number | null;
  temperature_max_c: number | null;
  precip_mm: number | null;
  precip_probability_max_pct: number | null;
  temperature_min_nws_c?: number | null;
  temperature_max_nws_c?: number | null;
  precip_probability_max_nws_pct?: number | null;
  day_period: DayPart | null;
  night_period: DayPart | null;
};

export type NarrativePeriod = {
  number: number;
  name: string;
  start: string;
  end: string;
  is_daytime: boolean;
  temperature_c: number | null;
  pop: number | null;
  short: string;
  detailed: string;
  icon: WeatherIconName;
};

export type Alert = {
  id: string;
  event: string;
  severity: string;
  urgency: string;
  certainty: string;
  message_type: string;
  headline: string | null;
  description: string | null;
  instruction: string | null;
  area: string;
  zones: string[];
  references: string[];
  sent: string | null;
  onset: string | null;
  ends: string | null;
  expires: string | null;
};

export type TideEvent = {
  time: string;
  height_m: number;
  kind: "high" | "low";
  /** A high at or above `king_threshold_m` (TASK-0021). */
  king: boolean;
};

export type WaterLevel = {
  time: string;
  observed_m: number;
  predicted_m: number;
  surge_m: number;
};

export type Tides = {
  station: string | null;
  extremes: TideEvent[];
  /** The 98th percentile of the coming year's predicted highs, m above MLLW. */
  king_threshold_m: number | null;
  water_level: {
    station: string;
    latest: WaterLevel | null;
    series: WaterLevel[];
  } | null;
};

export type AirReading = {
  time: string;
  parameter: string;
  aqi: number | null;
  category: string;
  color: string;
  concentration: number | null;
  site: string | null;
};

export type AirQuality = {
  current: {
    aqi: number;
    category: string;
    color: string;
    kind: "observed" | "modelled";
    source: string;
    time: string;
    dominant: string | null;
    site: string | null;
  } | null;
  pollutants: AirReading[];
  hourly: AirReading[];
};

export type ForecastIssue = {
  source: string;
  model: string;
  issued_at: string;
} | null;

export type MarineWind = {
  direction: string | null;
  min_kt: number;
  max_kt: number;
  gust_kt: number | null;
  min_ms: number;
  max_ms: number;
  gust_ms: number | null;
};

export type MarineWaves = { min_ft: number; max_ft: number; min_m: number; max_m: number };

export type MarineZone = {
  zone: string;
  name: string;
  issued_at: string | null;
  periods: {
    number: number;
    name: string;
    text: string;
    wind: MarineWind | null;
    waves: MarineWaves | null;
  }[];
};

export type MarineHour = {
  time: string;
  wave_height_m: number | null;
  wave_period_s: number | null;
  wave_dir_deg: number | null;
  sst_c: number | null;
  kind: "model";
};

export type Marine = { zones: MarineZone[]; hours: MarineHour[]; alerts: Alert[] };

export type SourceLabel = {
  source: string;
  station: string;
  /** `partial`: a rollup under 18 hours, shown only when nothing else covers the day. */
  kind: "observed" | "modelled" | "partial";
  hours?: number | null;
};

/** Hollow past days, the overdue ones (past the ERA5 lag) and ERA5's newest day (TASK-0051). */
export type HistoryCoverage = {
  missing: string[];
  overdue: string[];
  era5_through: string | null;
};

export type HistoryDay = {
  date: string;
  tmax_c: number | null;
  tmin_c: number | null;
  tmean_c: number | null;
  precip_mm: number | null;
  gust_ms: number | null;
  hdd: number | null;
  cdd: number | null;
  normal_tmax_c: number | null;
  normal_tmin_c: number | null;
  normal_precip_mm: number | null;
  anomaly_c: number | null;
  sources: { temperature: SourceLabel | null; precip: SourceLabel | null };
};

export type ClimateRecord = { value_c: number; year: number; tied: boolean };

export type Climate = {
  date: string;
  station: { id: string; name: string; period: string | null };
  normal: { tmax_c: number | null; tmin_c: number | null; precip_mm: number | null };
  records: { high: ClimateRecord; low: ClimateRecord; years: number } | null;
  observed: {
    tmax_c: number | null;
    tmin_c: number | null;
    station: string | null;
    hours?: number | null;
  };
  departure_high_c: number | null;
  departure_low_c: number | null;
  new_record: "high" | "low" | null;
  month: HistoryDay[];
  /** Rain since October 1 against normal (TASK-0027). */
  water_year: WaterYear;
};

export type WaterYear = {
  water_year: number;
  start: string;
  through: string;
  series: { date: string; cumulative_mm: number; normal_mm: number; source: string | null }[];
  total_mm: number;
  normal_to_date_mm: number;
  percent_of_normal: number | null;
  missing_days: number;
  sources: Record<string, number>;
  context: {
    wettest: { water_year: number; total_mm: number };
    driest: { water_year: number; total_mm: number };
    rank: number;
    of: number;
    first_year: number;
    last_year: number;
  } | null;
};

export type ReadModels = {
  "now.json": Envelope & {
    primary: string | null;
    stations: Record<string, Observation>;
    /** Display names by station id (TASK-0017). */
    station_names: Record<string, string>;
    /** The primary station since local midnight (TASK-0017). */
    today: TodaySummary;
    /** Today in a sentence (TASK-0064); absent in documents published before it. */
    summary?: { clauses: SummaryClause[]; generated_from: unknown };
    frost?: FrostTonight | null;
  };
  "hourly.json": Envelope & {
    station: string | null;
    observations: Observation[];
    forecast: ForecastIssue;
    /** The source in use per variable (TASK-0119); absent in older documents. */
    selection?: SelectionEntry[];
    hours: ForecastHour[];
  };
  "daily.json": Envelope & {
    forecast: ForecastIssue;
    selection?: SelectionEntry[];
    days: ForecastDay[];
    periods: NarrativePeriod[];
  };
  /** The active alerts in banner order, and the digest the 15-minute poller compares (TASK-0013). */
  "alerts.json": Envelope & { digest: string; alerts: Alert[] };
  /** Greenbank tides for 7 days and the last 24 h of Port Townsend surge (TASK-0014). */
  "tides.json": Envelope & Tides;
  /** US AQI now (AirNow when recent, else CAMS) and the next 24 hours (TASK-0015). */
  "air.json": Envelope & AirQuality;
  "almanac.json": Envelope & { days: SkyDay[]; next_phases: MoonPhases; tonight?: Tonight };
  /** PZZ133/PZZ134 zone text, model waves and marine alerts (TASK-0024). */
  "marine.json": Envelope & Marine;
  /** The last 366 local days by the history source rule (TASK-0025). */
  "history.json": Envelope & { days: HistoryDay[]; coverage?: HistoryCoverage };
  /** Today against the Coupeville normal and records, and this month (TASK-0026). */
  "climate.json": Envelope & Climate;
  /** The nightly forecast scores (TASK-0057, TASK-0058); published by the verify job. */
  "verification.json": Envelope & Verification;
  /** Degree days, chill hours and 6 cm soil temperature (TASK-0082, TASK-0083). */
  "garden.json": Envelope & Partial<Garden>;
  /** "Good day for…" windows per activity (TASK-0084). */
  "planner.json": Envelope & Partial<Planner>;
  /** The next 2 hours of rain, refreshed every 15 minutes (TASK-0088). */
  "nowcast.json": Envelope & Partial<Nowcast>;
};

export type ReadModelName = keyof ReadModels;

const inFlight = new Map<ReadModelName, Promise<unknown>>();

/**
 * Read a model. Concurrent reads of the same model share one request, so two cards that
 * need `tides.json` cost one fetch. Each caller's `signal` aborts only its own wait.
 */
export function fetchReadModel<N extends ReadModelName>(
  name: N,
  signal?: AbortSignal,
): Promise<ReadModels[N]> {
  const aborted = () => new DOMException("The read was aborted.", "AbortError");
  if (signal?.aborted) return Promise.reject(aborted());
  let shared = inFlight.get(name) as Promise<ReadModels[N]> | undefined;
  if (!shared) {
    shared = apiFetch<ReadModels[N]>(`/data/${name}`).finally(() => inFlight.delete(name));
    inFlight.set(name, shared);
  }
  if (!signal) return shared;
  return new Promise((resolve, reject) => {
    const onAbort = () => reject(aborted());
    signal.addEventListener("abort", onAbort, { once: true });
    shared.then(resolve, reject).finally(() => signal.removeEventListener("abort", onAbort));
  });
}
