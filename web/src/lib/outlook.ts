/** The week view's shared scale and alert significance (TASK-0019). */
import type { Alert, ForecastDay } from "../api/readModels";
import { temperatureValue, type UnitSystem } from "./units";

export type WeekScale = { min: number; max: number };

/** The week's lowest low to its highest high, rounded to whole degrees in ``units``. */
export function weekScale(days: ForecastDay[], units: UnitSystem): WeekScale | null {
  const values = days
    .flatMap((d) => [d.temperature_min_c, d.temperature_max_c])
    .filter((v): v is number => v !== null)
    .map((c) => temperatureValue(c, units));
  if (values.length === 0) return null;
  const min = Math.floor(Math.round(Math.min(...values) * 10) / 10);
  const max = Math.ceil(Math.round(Math.max(...values) * 10) / 10);
  return { min, max: max > min ? max : min + 1 };
}

/** The bar's left edge and width as fractions of the scale; ``null`` without both ends. */
export function rangeBar(
  lowC: number | null,
  highC: number | null,
  scale: WeekScale,
  units: UnitSystem,
): { left: number; width: number } | null {
  if (lowC === null || highC === null) return null;
  const span = scale.max - scale.min;
  const at = (c: number) =>
    Math.min(1, Math.max(0, (temperatureValue(c, units) - scale.min) / span));
  const left = at(Math.min(lowC, highC));
  return { left, width: Math.max(0, at(Math.max(lowC, highC)) - left) };
}

export type Significance = "warning" | "watch" | "advisory" | "statement";

/** From the event name's last word, as the banner order does (TASK-0013). */
export function significance(alert: Pick<Alert, "event">): Significance {
  const event = alert.event.trim();
  if (event.endsWith("Warning")) return "warning";
  if (event.endsWith("Watch")) return "watch";
  if (event.endsWith("Advisory")) return "advisory";
  return "statement";
}

export const AFD_URL = "https://forecast.weather.gov/product.php?site=SEW&issuedby=SEW&product=AFD";
