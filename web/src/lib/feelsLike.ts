/** NWS apparent temperature (TASK-0017): wind chill when cold and windy, heat index when hot. */
import { cToF, msToMph } from "./units";

const fToC = (f: number) => ((f - 32) * 5) / 9;

/** NWS wind chill (°F), valid at or below 50 °F with wind of at least 3 mph. */
export function windChillF(tempF: number, windMph: number): number {
  const v = windMph ** 0.16;
  return 35.74 + 0.6215 * tempF - 35.75 * v + 0.4275 * tempF * v;
}

/** NWS heat index (°F): the Steadman simple form, then Rothfusz with its adjustments. */
export function heatIndexF(tempF: number, rh: number): number {
  const simple = 0.5 * (tempF + 61 + (tempF - 68) * 1.2 + rh * 0.094);
  if ((simple + tempF) / 2 < 80) return simple;
  let hi =
    -42.379 +
    2.04901523 * tempF +
    10.14333127 * rh -
    0.22475541 * tempF * rh -
    0.00683783 * tempF * tempF -
    0.05481717 * rh * rh +
    0.00122874 * tempF * tempF * rh +
    0.00085282 * tempF * rh * rh -
    0.00000199 * tempF * tempF * rh * rh;
  if (rh < 13 && tempF >= 80 && tempF <= 112) {
    hi -= ((13 - rh) / 4) * Math.sqrt((17 - Math.abs(tempF - 95)) / 17);
  } else if (rh > 85 && tempF >= 80 && tempF <= 87) {
    hi += ((rh - 85) / 10) * ((87 - tempF) / 5);
  }
  return hi;
}

/** The "feels like" temperature in °C, or the air temperature when neither index applies. */
export function feelsLikeC(
  tempC: number | null,
  windMs: number | null,
  humidityPct: number | null,
): number | null {
  if (tempC === null) return null;
  const f = cToF(tempC);
  const mph = windMs === null ? 0 : msToMph(windMs);
  if (f <= 50 && mph >= 3) return fToC(windChillF(f, mph));
  if (f >= 80 && humidityPct !== null) return fToC(heatIndexF(f, humidityPct));
  return tempC;
}
