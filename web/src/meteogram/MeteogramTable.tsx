import type { ForecastHour } from "../api/readModels";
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
    <details className="meteogram-table">
      <summary>Show as table</summary>
      <div className="meteogram-table-scroll" tabIndex={0} aria-label="Hourly forecast table">
        <table>
          <caption className="visually-hidden">The next 48 hours, hour by hour</caption>
          <thead>
            <tr>
              <th scope="col">Hour</th>
              <th scope="col">Temp ({deg})</th>
              <th scope="col">Feels</th>
              <th scope="col">Rain %</th>
              <th scope="col">Rain ({units === "US" ? "in" : "mm"})</th>
              <th scope="col">Wind ({units === "US" ? "mph" : "m/s"})</th>
            </tr>
          </thead>
          <tbody>
            {hours.map((h) => (
              <tr key={h.valid_at}>
                <th scope="row">{hourLabel(h.valid_at)}</th>
                <td>{temp(h.temperature_c)}</td>
                <td>{temp(feelsLikeC(h.temperature_c, h.wind_speed_ms, h.humidity_pct))}</td>
                <td>{h.precip_probability_pct ?? "—"}</td>
                <td>{rain(h.precip_mm)}</td>
                <td>
                  {compass(h.wind_dir_deg)} {speed(h.wind_speed_ms)}
                  {h.wind_gust_ms !== null && ` G${speed(h.wind_gust_ms)}`}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}
