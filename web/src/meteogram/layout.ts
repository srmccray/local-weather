/**
 * The meteogram's pure geometry (TASK-0066): rows, rain intensity, wind arrows, label thinning
 * and the scrub readout. Everything here is total over its inputs and tested by tables.
 */
import { compass, msToMph, temperatureValue, type UnitSystem } from "../lib/units";
import { hourLabel } from "../lib/chart";
import { feelsLikeC } from "../lib/feelsLike";
import type { ForecastHour } from "../api/readModels";

export const W = 720;
export const LEFT = 36;
export const RIGHT = W - 30;
/** The axis labels are HTML at a fixed size, so the room they need is in CSS px (TASK-0129). */
export const LABEL_ROOM_PX = { left: 32, right: 40 } as const;

/**
 * The plot's left and right edges in viewBox units for a chart drawn ``widthPx`` wide: the
 * fixed ``LEFT`` and ``RIGHT`` at 720 px or more, and wider margins on a phone, so the
 * temperature and chance labels sit clear of the plot (ADR-0037 §7).
 */
export function plotEdges(widthPx: number): readonly [number, number] {
  if (!(widthPx > 0)) return [LEFT, RIGHT];
  const units = W / widthPx;
  return [
    Math.max(LEFT, Math.ceil(LABEL_ROOM_PX.left * units)),
    Math.min(RIGHT, W - Math.ceil(LABEL_ROOM_PX.right * units)),
  ];
}

export const ICONS_H = 22; // a strip of condition icons above the chart, outside the SVG
export const TEMP = [10, 132] as const;
export const RAIN = [142, 196] as const;
export const WIND = [206, 236] as const;
export const H = 252;

/** Rain-rate breaks in mm/h, after the NWS light, moderate, heavy and violent classes. */
export const INTENSITY_MM = [0.5, 2.5, 7.5] as const;

/** 0 for a dry hour, else 1 (light) to 4 (violent): the `--water-N` that colours its bar. */
export function intensity(mm: number | null): number {
  if (mm === null || mm <= 0) return 0;
  let level = 1;
  for (const brk of INTENSITY_MM) if (mm >= brk) level += 1;
  return level;
}

/** The rain axis top in mm/h: at least 2.5, rounded up to the next whole mm, so drizzle shows. */
export function rainTop(mm: (number | null)[]): number {
  const max = Math.max(0, ...mm.map((v) => v ?? 0));
  return Math.max(INTENSITY_MM[1], Math.ceil(max));
}

/** Wind-arrow length as a share of the full length: 0.4 when calm, 1 at the window's top speed. */
export function arrowScale(speed: number | null, top: number): number {
  if (speed === null || top <= 0) return 0.4;
  return 0.4 + 0.6 * Math.min(1, Math.max(0, speed) / top);
}

/** Every how many hours to label the axis: 6 on a wide chart, 12 when it is under 400 px. */
export const labelEvery = (widthPx: number) => (widthPx > 0 && widthPx < 400 ? 12 : 6);

/** Clamp a scrub index to the hours, with whole-number steps. */
export const clampIndex = (i: number, n: number) =>
  n <= 0 ? 0 : Math.min(n - 1, Math.max(0, Math.round(i)));

/** The key-to-index table: arrows move an hour, PageUp/PageDown six, Home/End the ends. */
export function keyTarget(key: string, index: number, n: number): number | undefined {
  const to: Record<string, number> = {
    ArrowRight: index + 1,
    ArrowUp: index + 1,
    ArrowLeft: index - 1,
    ArrowDown: index - 1,
    PageDown: index + 6,
    PageUp: index - 6,
    Home: 0,
    End: n - 1,
  };
  return key in to ? clampIndex(to[key], n) : undefined;
}

const speed = (ms: number, units: UnitSystem) => (units === "US" ? msToMph(ms) : ms);

/** What the readout says for one hour: time, temperature, feels like, rain, wind. */
export function readout(h: ForecastHour, units: UnitSystem): string {
  const deg = units === "US" ? "°F" : "°C";
  const speedUnit = units === "US" ? "mph" : "m/s";
  const temp =
    h.temperature_c === null
      ? "—"
      : `${Math.round(temperatureValue(h.temperature_c, units))} ${deg}`;
  const feels = feelsLikeC(h.temperature_c, h.wind_speed_ms, h.humidity_pct);
  const feelsText =
    feels !== null && h.temperature_c !== null && Math.abs(feels - h.temperature_c) >= 0.5
      ? ` (feels ${Math.round(temperatureValue(feels, units))}°)`
      : "";
  const rain = `rain ${h.precip_probability_pct ?? 0}%`;
  const wind =
    h.wind_speed_ms === null
      ? "wind —"
      : `wind ${compass(h.wind_dir_deg)} ${Math.round(speed(h.wind_speed_ms, units))}` +
        (h.wind_gust_ms !== null ? ` gusting ${Math.round(speed(h.wind_gust_ms, units))}` : "") +
        ` ${speedUnit}`;
  return `${hourLabel(h.valid_at)}: ${temp}${feelsText}, ${rain}, ${wind}`;
}
