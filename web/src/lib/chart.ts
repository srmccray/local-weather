/** Pure geometry and wording for the next-48-hours chart (TASK-0018). Zero dependencies. */
import type { ForecastHour, SkyDay } from "../api/readModels";
import { SITE_TZ } from "./time";

export type Scale = (value: number) => number;

/** A linear map from ``domain`` onto ``range``; a zero-width domain maps to the range middle. */
export function linearScale(domain: [number, number], range: [number, number]): Scale {
  const [d0, d1] = domain;
  const [r0, r1] = range;
  if (d1 === d0) return () => (r0 + r1) / 2;
  return (v) => r0 + ((v - d0) / (d1 - d0)) * (r1 - r0);
}

/** A domain covering ``values`` plus ``pad``, rounded out to multiples of ``step``. */
export function niceDomain(values: (number | null)[], pad: number, step: number): [number, number] {
  const present = values.filter((v): v is number => v !== null && Number.isFinite(v));
  if (present.length === 0) return [0, step];
  const lo = Math.floor((Math.min(...present) - pad) / step) * step;
  const hi = Math.ceil((Math.max(...present) + pad) / step) * step;
  return hi > lo ? [lo, hi] : [lo, lo + step];
}

const fmt = (n: number) => String(Math.round(n * 10) / 10);

/** An SVG path through the present values; a null hour starts a new segment (no interpolation). */
export function linePath(values: (number | null)[], x: Scale, y: Scale): string {
  let path = "";
  let open = false;
  values.forEach((v, i) => {
    if (v === null || !Number.isFinite(v)) {
      open = false;
      return;
    }
    path += `${open ? "L" : "M"}${fmt(x(i))} ${fmt(y(v))}`;
    open = true;
  });
  return path;
}

/** The number of points ``linePath`` draws. */
export const pathPoints = (path: string) => (path.match(/[ML]/g) ?? []).length;

export type Bar = {
  index: number;
  x: number;
  y: number;
  width: number;
  height: number;
  value: number;
};

/** One bar per present value, centred on its hour, rising from ``y(0)``. */
export function bars(values: (number | null)[], x: Scale, y: Scale, width: number): Bar[] {
  const base = y(0);
  return values.flatMap((v, index) => {
    if (v === null || !Number.isFinite(v)) return [];
    const top = y(v);
    return [
      {
        index,
        x: x(index) - width / 2,
        y: Math.min(top, base),
        width,
        height: Math.abs(base - top),
        value: v,
      },
    ];
  });
}

export type Interval = { start: number; end: number };

/**
 * Night clipped to ``[start, end]``, in epoch milliseconds: sunset to the next sunrise, or with
 * `civil` civil dusk to civil dawn (falling back to the sun where twilight is missing).
 */
export function nightIntervals(
  days: SkyDay[],
  start: number,
  end: number,
  civil = false,
): Interval[] {
  const rise = (d: SkyDay) => (civil ? (d.sun.civil_dawn ?? d.sun.sunrise) : d.sun.sunrise);
  const fall = (d: SkyDay) => (civil ? (d.sun.civil_dusk ?? d.sun.sunset) : d.sun.sunset);
  const sun = days
    .filter((d) => rise(d) && fall(d))
    .map((d) => ({ rise: Date.parse(rise(d)!), set: Date.parse(fall(d)!) }))
    .sort((a, b) => a.rise - b.rise);
  if (sun.length === 0) return [];
  const raw: Interval[] = [{ start: -Infinity, end: sun[0].rise }];
  sun.forEach((d, i) => raw.push({ start: d.set, end: sun[i + 1]?.rise ?? Infinity }));
  return raw
    .map((n) => ({ start: Math.max(n.start, start), end: Math.min(n.end, end) }))
    .filter((n) => n.end > n.start);
}

export const LIKELY = 50;
export const CHANCE = 30;

const hourFmt = new Intl.DateTimeFormat("en-US", { hour: "numeric", timeZone: SITE_TZ });
const weekdayFmt = new Intl.DateTimeFormat("en-US", { weekday: "long", timeZone: SITE_TZ });
const dateKey = new Intl.DateTimeFormat("en-CA", { timeZone: SITE_TZ });

/** The site's local calendar date of an instant, as "YYYY-MM-DD". */
export const localDate = (iso: string) => dateKey.format(new Date(iso));

export const hourLabel = (iso: string) => hourFmt.format(new Date(iso));

/** "3 PM", "3 PM tomorrow" or "Saturday 3 PM", relative to ``now`` in the site's zone. */
export function whenLabel(iso: string, now: Date): string {
  const at = new Date(iso);
  const days = Math.round(
    (Date.parse(dateKey.format(at)) - Date.parse(dateKey.format(now))) / 86_400_000,
  );
  if (days <= 0) return hourFmt.format(at);
  if (days === 1) return `${hourFmt.format(at)} tomorrow`;
  return `${weekdayFmt.format(at)} ${hourFmt.format(at)}`;
}

/** The chart's caption: when rain starts (or stops, if it is raining now). */
export function nextRain(hours: ForecastHour[], now: Date): string {
  const p = (h: ForecastHour) => h.precip_probability_pct ?? 0;
  if (hours.length > 0 && p(hours[0]) >= LIKELY) {
    const dry = hours.find((h) => p(h) < LIKELY);
    return dry
      ? `Rain likely through ${whenLabel(dry.valid_at, now)}`
      : `Rain likely for the next ${hours.length} hours`;
  }
  const likely = hours.find((h) => p(h) >= LIKELY);
  if (likely) return `Rain likely after ${whenLabel(likely.valid_at, now)}`;
  const chance = hours.find((h) => p(h) >= CHANCE);
  if (chance) return `Chance of rain after ${whenLabel(chance.valid_at, now)}`;
  return `No rain expected in the next ${hours.length || 48} hours`;
}

/** The hours from the one containing ``now``, at most ``count``. */
export function upcomingHours(hours: ForecastHour[], now: Date, count = 48): ForecastHour[] {
  const from = now.getTime() - 3_600_000;
  return hours.filter((h) => Date.parse(h.valid_at) > from).slice(0, count);
}

/** The hour index nearest a horizontal position within ``[left, right]``. */
export function indexAt(x: number, left: number, right: number, count: number): number {
  if (count <= 1 || right <= left) return 0;
  const i = Math.round(((x - left) / (right - left)) * (count - 1));
  return Math.min(count - 1, Math.max(0, i));
}
