/** Pure layout and colour bins for the history heatmap (TASK-0025). Dates are YYYY-MM-DD. */
import type { HistoryCoverage, SourceLabel } from "../api/readModels";

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/** Monday 0 ... Sunday 6, from the calendar date alone (no time zone involved). */
export function weekday(date: string): number {
  return (new Date(`${date}T12:00:00Z`).getUTCDay() + 6) % 7;
}

/** The dates as week columns of 7 (Monday first); ``null`` pads the first and last weeks. */
export function weeks(dates: string[]): (string | null)[][] {
  if (dates.length === 0) return [];
  const cells: (string | null)[] = [...Array(weekday(dates[0])).fill(null), ...dates];
  while (cells.length % 7 !== 0) cells.push(null);
  const out: (string | null)[][] = [];
  for (let i = 0; i < cells.length; i += 7) out.push(cells.slice(i, i + 7));
  return out;
}

/** A label for each week where a month starts, at least ``gap`` weeks after the last. */
export function monthLabels(cols: (string | null)[][], gap = 4): { label: string; week: number }[] {
  const out: { label: string; week: number }[] = [];
  let last = "";
  cols.forEach((col, week) => {
    const first = col.find((d) => d !== null);
    if (!first) return;
    const month = first.slice(0, 7);
    if (month === last) return;
    last = month;
    const previous = out[out.length - 1];
    if (!previous || week - previous.week >= gap) {
      out.push({ label: MONTHS[Number(first.slice(5, 7)) - 1], week });
    }
  });
  return out;
}

/** Temperature anomaly bins: -3 (5 °C or more below normal) to 3 (5 °C or more above). */
export function anomalyBin(anomaly: number | null): number | null {
  if (anomaly === null) return null;
  const size = Math.abs(anomaly);
  const step = size >= 5 ? 3 : size >= 3 ? 2 : size >= 1 ? 1 : 0;
  return anomaly < 0 ? -step : step;
}

/** Rain bins: 0 dry, 1 under 2.5 mm, 2 under 10, 3 under 25, 4 at least 25 mm. */
export function rainBin(mm: number | null): number | null {
  if (mm === null) return null;
  if (mm <= 0) return 0;
  return mm < 2.5 ? 1 : mm < 10 ? 2 : mm < 25 ? 3 : 4;
}

/**
 * "observed at KNUW", "observed at KPAE, 7 of 24 hours" (a partial day), "ERA5 (modelled)",
 * "CoCoRaHS Greenbank", "Coupeville".
 */
export function sourceText(label: SourceLabel | null): string {
  if (!label) return "no record";
  switch (label.source) {
    case "nws-observed":
      return label.kind === "partial" && label.hours != null
        ? `observed at ${label.station}, ${label.hours} of 24 hours`
        : `observed at ${label.station}`;
    case "era5":
      return "ERA5 (modelled)";
    case "cocorahs-greenbank":
      return "CoCoRaHS Greenbank";
    case "acis-coupeville":
      return "Coupeville (observed)";
    default:
      return `${label.source} (${label.kind})`;
  }
}

/** Keyboard movement in the grid: up/down by day, left/right by week, Home/End to the ends. */
export function move(index: number, key: string, count: number): number {
  const target =
    key === "ArrowDown"
      ? index + 1
      : key === "ArrowUp"
        ? index - 1
        : key === "ArrowRight"
          ? index + 7
          : key === "ArrowLeft"
            ? index - 7
            : key === "Home"
              ? 0
              : key === "End"
                ? count - 1
                : index;
  return target < 0 || target >= count ? index : target;
}

const monthDay = (date: string) =>
  new Date(`${date}T12:00:00Z`).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
const days = (n: number) => `${n} ${n === 1 ? "day" : "days"}`;

/**
 * "ERA5 through Dec 18; 5 recent days pending", or "3 days missing" (a warning) once any
 * hollow day is past the ERA5 lag (TASK-0051). Null with no coverage or nothing to say.
 */
export function coverageText(
  coverage: HistoryCoverage | undefined,
): { text: string; warn: boolean } | null {
  if (!coverage) return null;
  if (coverage.overdue.length > 0) {
    return { text: `${days(coverage.overdue.length)} missing`, warn: true };
  }
  const through = coverage.era5_through ? `ERA5 through ${monthDay(coverage.era5_through)}` : null;
  const n = coverage.missing.length;
  const pending = n > 0 ? `${n} recent ${n === 1 ? "day" : "days"} pending` : null;
  const text = [through, pending].filter(Boolean).join("; ");
  return text ? { text, warn: false } : null;
}
