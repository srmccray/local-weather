/**
 * Condition icons from words and numbers (TASK-0067). Pure.
 * `conditionFromText` mirrors `forecasts/periods.py` RULES; `tests/fixtures/icon_cases.json`
 * is checked against both, so the outlook (server-mapped) and the hero (mapped here) agree.
 */
import type { ForecastHour, WeatherIconName } from "../api/readModels";

const RULES: [WeatherIconName, string[]][] = [
  ["thunder", ["thunder", "t-storm", "tstorm"]],
  ["sleet", ["sleet", "freezing", "ice pellets", "wintry mix"]],
  ["snow", ["snow", "flurr", "wintry", "blizzard"]],
  ["heavy-rain", ["heavy rain"]],
  ["showers", ["shower"]],
  ["rain", ["rain"]],
  ["drizzle", ["drizzle"]],
  ["fog", ["fog", "haze", "smoke", "mist"]],
  ["wind", ["wind", "breezy", "blustery", "gust"]],
  ["partly", ["partly", "mostly sunny", "mostly clear", "becoming sunny"]],
  ["cloudy", ["cloudy", "overcast", "cloud"]],
  ["clear", ["sunny", "clear", "fair"]],
];

/** An icon for NWS wording ("Light Rain", "Fog/Mist"); unknown or empty text is `cloudy`. */
export function conditionFromText(text: string | null | undefined): WeatherIconName {
  const t = (text ?? "").toLowerCase();
  for (const [name, words] of RULES) if (words.some((w) => t.includes(w))) return name;
  return "cloudy";
}

/** Thresholds for an hourly forecast, in mm/h and percent. */
export const HEAVY_MM = 4;
export const RAIN_MM = 0.25;
export const DRIZZLE_MM = 0.5;
export const LIKELY_POP = 40;

/** An icon for one forecast hour, from precipitation, temperature and sky cover. */
export function conditionFromHour(h: ForecastHour): WeatherIconName {
  const mm = h.precip_mm ?? 0;
  const wet = mm >= RAIN_MM || (h.precip_probability_pct ?? 0) >= LIKELY_POP;
  if (wet) {
    if (h.temperature_c !== null && h.temperature_c <= 0) return "snow";
    if (h.temperature_c !== null && h.temperature_c <= 1.5) return "sleet";
    if (mm >= HEAVY_MM) return "heavy-rain";
    return mm > 0 && mm < DRIZZLE_MM ? "drizzle" : "rain";
  }
  const cover = h.sky_cover_pct;
  if (cover === null) return "cloudy";
  if (cover < 25) return "clear";
  if (cover < 70) return "partly";
  return "cloudy";
}
