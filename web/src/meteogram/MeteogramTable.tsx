import type { ForecastHour } from "../api/readModels";
import { ChartTable } from "../charts/ChartTable";
import { hourLabel } from "../lib/chart";
import { feelsLikeC } from "../lib/feelsLike";
import { compass, mmToIn, msToMph, temperatureValue, type UnitSystem } from "../lib/units";

/** The meteogram's numbers as a table, behind a disclosure (TASK-0066). */
export function MeteogramTable({ hours, units }: { hours: ForecastHour[]; units: UnitSystem }) {
  const deg = units === "US" ? "°F" : "°C";
  const temp = (c: number | null) =>
    c === null ? "—" : `${Math.round(temperatureValue(c, units))}°`;
  const speed = (ms: number | null) =>
    ms === null ? "—" : String(Math.round(units === "US" ? msToMph(ms) : ms));
  const rain = (mm: number | null) =>
    mm === null ? "—" : units === "US" ? mmToIn(mm).toFixed(2) : mm.toFixed(1);
  return (
    <ChartTable
      caption="The next 48 hours, hour by hour"
      columns={[
        "Hour",
        `Temp (${deg})`,
        "Feels",
        "Rain %",
        `Rain (${units === "US" ? "in" : "mm"})`,
        `Wind (${units === "US" ? "mph" : "m/s"})`,
      ]}
      rows={hours.map((h) => ({
        key: h.valid_at,
        cells: [
          hourLabel(h.valid_at),
          temp(h.temperature_c),
          temp(feelsLikeC(h.temperature_c, h.wind_speed_ms, h.humidity_pct)),
          String(h.precip_probability_pct ?? "—"),
          rain(h.precip_mm),
          `${compass(h.wind_dir_deg)} ${speed(h.wind_speed_ms)}${
            h.wind_gust_ms !== null ? ` G${speed(h.wind_gust_ms)}` : ""
          }`,
        ],
      }))}
    />
  );
}
