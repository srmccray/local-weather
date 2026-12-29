/**
 * Where the forecast comes from (TASK-0120, ADR-0035 §6).
 *
 * `hourly.json` and `daily.json` carry the blend chosen each night and NWS's own values
 * beside it. The Forecast setting, Best or NWS, is remembered on this device and picks
 * between them here, so every card draws the same numbers.
 */
import type { SelectionScore } from "../api/verificationModels";
import type { ForecastDay, ForecastHour } from "../api/readModels";
import { readPref, writePref } from "../lib/storage";
import type { UnitSystem } from "../lib/units";
import { sourceName } from "../verification/rank";

/** A pick as published in the forecast read models. */
export type SelectionEntry = SelectionScore & {
  /** Hours ahead that kept NWS's value because the chosen source had none. */
  filled_hours: number;
  /** The chosen source's newest forecast is out of date, so NWS is used for now. */
  stale: boolean;
};

export type ForecastChoice = "best" | "nws";

const KEY = "lw.forecast";

export function loadForecastChoice(storage?: Storage): ForecastChoice {
  return readPref(KEY, storage) === "nws" ? "nws" : "best";
}

export function saveForecastChoice(choice: ForecastChoice, storage?: Storage): void {
  writePref(KEY, choice, storage);
}

const own = <T>(nws: T | null | undefined, shown: T | null): T | null =>
  nws === undefined ? shown : nws;

/** Each hour with NWS's own temperature and rain chance; documents without them are kept. */
export function hoursAsNws(hours: ForecastHour[]): ForecastHour[] {
  return hours.map((h) => ({
    ...h,
    temperature_c: own(h.temperature_nws_c, h.temperature_c),
    precip_probability_pct: own(h.precip_probability_nws_pct, h.precip_probability_pct),
  }));
}

/** Each day with NWS's own high, low and highest rain chance. */
export function daysAsNws(days: ForecastDay[]): ForecastDay[] {
  return days.map((d) => ({
    ...d,
    temperature_min_c: own(d.temperature_min_nws_c, d.temperature_min_c),
    temperature_max_c: own(d.temperature_max_nws_c, d.temperature_max_c),
    precip_probability_max_pct: own(d.precip_probability_max_nws_pct, d.precip_probability_max_pct),
  }));
}

/** The shift applied, as the change to the source's values: "−0.9°F", "+0.4°C". */
export function adjustment(biasC: number, units: UnitSystem): string {
  const value = Math.round(-biasC * (units === "US" ? 1.8 : 1) * 10) / 10;
  const unit = units === "US" ? "°F" : "°C";
  return `${value > 0 ? "+" : "−"}${Math.abs(value).toFixed(1)}${unit}`;
}

const LABEL: Record<SelectionScore["variable"], string> = {
  temperature: "Temperature",
  rain_chance: "Rain chance",
};

/** Whether the shown values for this pick come from a source other than NWS. */
export function inUse(entry: SelectionEntry, choice: ForecastChoice): boolean {
  return choice === "best" && !entry.fallback && !entry.stale && entry.source !== "nws";
}

/**
 * One line per variable: "Temperature from ECMWF, best over the last 90 days, adjusted
 * −0.9°F", or "Temperature from NWS: 3 of 14 days scored".
 */
export function sourceLine(
  entry: SelectionEntry,
  choice: ForecastChoice,
  units: UnitSystem,
): string {
  const label = LABEL[entry.variable];
  if (choice === "nws") return `${label} from NWS, as chosen in the profile menu`;
  if (entry.stale) return `${label} from NWS for now: ${sourceName(entry)} is out of date`;
  if (entry.fallback) return `${label} from NWS: ${entry.reason}`;
  const shift = entry.bias_c !== 0 ? `, adjusted ${adjustment(entry.bias_c, units)}` : "";
  return `${label} from ${sourceName(entry)}, ${entry.reason}${shift}`;
}

/** The lines the 48 hours shows: temperature always, rain chance only when it is not NWS. */
export function sourceLines(
  selection: SelectionEntry[] | undefined,
  choice: ForecastChoice,
  units: UnitSystem,
): string[] {
  if (!selection) return [];
  return selection
    .filter((e) => e.variable === "temperature" || inUse(e, choice))
    .map((e) => sourceLine(e, choice, units));
}
