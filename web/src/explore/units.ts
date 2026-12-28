import type { UnitSystem } from "../lib/units";

/** Explorer values in the owner's units (TASK-0077). The API sends SI (`analytics/series.py`). */
export type Converter = { unit: string; convert: (v: number) => number; digits: number };

const same = (unit: string, digits = 1): Converter => ({ unit, convert: (v) => v, digits });

export function converter(apiUnit: string, units: UnitSystem): Converter {
  if (units === "Metric") {
    if (apiUnit === "m") return { unit: "km", convert: (v) => v / 1000, digits: 1 };
    return same(apiUnit, apiUnit === "mm" ? 1 : apiUnit === "°" || apiUnit === "%" ? 0 : 1);
  }
  switch (apiUnit) {
    case "°C":
      return { unit: "°F", convert: (v) => v * 1.8 + 32, digits: 1 };
    case "m/s":
      return { unit: "mph", convert: (v) => v * 2.23694, digits: 1 };
    case "mm":
      return { unit: "in", convert: (v) => v / 25.4, digits: 2 };
    case "hPa":
      return { unit: "inHg", convert: (v) => v * 0.02953, digits: 2 };
    case "m":
      return { unit: "mi", convert: (v) => v / 1609.344, digits: 1 };
    default:
      return same(apiUnit, 0);
  }
}

export function format(v: number, c: Converter): string {
  return `${c.convert(v).toFixed(c.digits)} ${c.unit}`;
}
