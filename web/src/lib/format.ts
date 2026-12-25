/** Edge-only unit formatting: values arrive in SI units (ADR-0022). */

export type TemperatureUnit = "F" | "C";
export type SpeedUnit = "mph" | "km/h" | "m/s";

const MISSING = "—";

export function celsiusToFahrenheit(celsius: number): number {
  return (celsius * 9) / 5 + 32;
}

export function formatTemperature(
  celsius: number | null | undefined,
  unit: TemperatureUnit = "F",
): string {
  if (celsius === null || celsius === undefined || !Number.isFinite(celsius)) return MISSING;
  const value = unit === "F" ? celsiusToFahrenheit(celsius) : celsius;
  const rounded = Math.round(value);
  return `${Object.is(rounded, -0) ? 0 : rounded}°${unit}`;
}

export function formatSpeed(
  metresPerSecond: number | null | undefined,
  unit: SpeedUnit = "mph",
): string {
  if (
    metresPerSecond === null ||
    metresPerSecond === undefined ||
    !Number.isFinite(metresPerSecond)
  )
    return MISSING;
  const factor = unit === "mph" ? 2.236936 : unit === "km/h" ? 3.6 : 1;
  return `${Math.round(metresPerSecond * factor)} ${unit}`;
}
