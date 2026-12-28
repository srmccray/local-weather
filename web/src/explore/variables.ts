/** The explorer's variables, matching the API allow-list in `analytics/series.py` (TASK-0075). */
export type Variable = { id: string; label: string; daily: boolean };

export const VARIABLES: Variable[] = [
  { id: "temperature_c", label: "Temperature", daily: false },
  { id: "dewpoint_c", label: "Dew point", daily: false },
  { id: "humidity_pct", label: "Humidity", daily: false },
  { id: "wind_speed_ms", label: "Wind speed", daily: false },
  { id: "wind_gust_ms", label: "Wind gust", daily: false },
  { id: "wind_dir_deg", label: "Wind direction", daily: false },
  { id: "pressure_hpa", label: "Pressure", daily: false },
  { id: "sea_level_pressure_hpa", label: "Sea-level pressure", daily: false },
  { id: "visibility_m", label: "Visibility", daily: false },
  { id: "precip_last_hour_mm", label: "Rain in the last hour", daily: false },
  { id: "daily.tmax_c", label: "Daily high", daily: true },
  { id: "daily.tmin_c", label: "Daily low", daily: true },
  { id: "daily.tmean_c", label: "Daily mean", daily: true },
  { id: "daily.precip_mm", label: "Daily rain", daily: true },
  { id: "daily.snow_mm", label: "Daily snow", daily: true },
  { id: "daily.wind_max_ms", label: "Daily peak wind", daily: true },
];

export function variable(id: string): Variable {
  return VARIABLES.find((v) => v.id === id) ?? VARIABLES[0];
}
