/** Unit system preference and SI conversions (TASK-0017). Values arrive in SI (ADR-0022). */

import { readPref, writePref } from "./storage";

export type UnitSystem = "US" | "Metric";

const KEY = "lw.units";
const MISSING = "—";

export function loadUnits(storage?: Pick<Storage, "getItem">): UnitSystem {
  return readPref(KEY, storage as Storage | undefined) === "Metric" ? "Metric" : "US";
}

export function saveUnits(units: UnitSystem, storage?: Pick<Storage, "setItem">): void {
  writePref(KEY, units, storage as Storage | undefined);
}

const present = (v: number | null | undefined): v is number =>
  v !== null && v !== undefined && Number.isFinite(v);

function round(value: number, digits = 0): string {
  const factor = 10 ** digits;
  const r = Math.round(value * factor) / factor;
  return (Object.is(r, -0) ? 0 : r).toFixed(digits);
}

export const cToF = (c: number) => (c * 9) / 5 + 32;
export const msToMph = (ms: number) => ms * 2.236936;
export const hpaToInHg = (hpa: number) => hpa * 0.0295299830714;
export const mmToIn = (mm: number) => mm / 25.4;

export function temperature(c: number | null | undefined, units: UnitSystem): string {
  if (!present(c)) return MISSING;
  return units === "US" ? `${round(cToF(c))}°F` : `${round(c)}°C`;
}

/** A bare number in the chosen unit (for compact rows and range bars). */
export function temperatureValue(c: number, units: UnitSystem): number {
  return units === "US" ? cToF(c) : c;
}

export function speed(ms: number | null | undefined, units: UnitSystem): string {
  if (!present(ms)) return MISSING;
  return units === "US" ? `${round(msToMph(ms))} mph` : `${round(ms)} m/s`;
}

export function pressure(hpa: number | null | undefined, units: UnitSystem): string {
  if (!present(hpa)) return MISSING;
  return units === "US" ? `${round(hpaToInHg(hpa), 2)} inHg` : `${round(hpa)} hPa`;
}

export function precipitation(mm: number | null | undefined, units: UnitSystem): string {
  if (!present(mm)) return MISSING;
  return units === "US" ? `${round(mmToIn(mm), 2)} in` : `${round(mm, 1)} mm`;
}

/** Season totals: "14.2 in", "361 mm". */
export function rainTotal(mm: number | null | undefined, units: UnitSystem): string {
  if (!present(mm)) return MISSING;
  return units === "US" ? `${round(mmToIn(mm), 1)} in` : `${round(mm)} mm`;
}

export function precipitationValue(mm: number, units: UnitSystem): number {
  return units === "US" ? mmToIn(mm) : mm;
}

/** A temperature difference: "+6°F", "−2°C", "±0°F". Converted, then rounded. */
export function temperatureDelta(c: number | null | undefined, units: UnitSystem): string {
  if (!present(c)) return MISSING;
  const value = Math.round(units === "US" ? c * 1.8 : c);
  const unit = units === "US" ? "°F" : "°C";
  if (value === 0) return `±0${unit}`;
  return `${value > 0 ? "+" : "−"}${Math.abs(value)}${unit}`;
}

/** Tide and water heights: feet (one decimal) or metres (two). */
export function height(m: number | null | undefined, units: UnitSystem): string {
  if (!present(m)) return MISSING;
  return units === "US" ? `${round(m * 3.28084, 1)} ft` : `${round(m, 2)} m`;
}

export function heightValue(m: number, units: UnitSystem): number {
  return units === "US" ? m * 3.28084 : m;
}

export function percent(value: number | null | undefined): string {
  return present(value) ? `${round(value)}%` : MISSING;
}

const POINTS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];

/** The 8-point compass name a wind comes from. */
export function compass(deg: number | null | undefined): string {
  if (!present(deg)) return MISSING;
  return POINTS[Math.round((((deg % 360) + 360) % 360) / 45) % 8];
}
