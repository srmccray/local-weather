import { describe, expect, it } from "vitest";
import type { ForecastHour, WeatherIconName } from "../api/readModels";
import cases from "../../../tests/fixtures/icon_cases.json" with { type: "json" };
import { conditionFromHour, conditionFromText } from "./conditions";

const ALL: WeatherIconName[] = [
  "clear",
  "partly",
  "cloudy",
  "drizzle",
  "rain",
  "heavy-rain",
  "showers",
  "sleet",
  "snow",
  "fog",
  "wind",
  "thunder",
];

const hour = (over: Partial<ForecastHour>): ForecastHour => ({
  valid_at: "2026-12-25T20:00:00Z",
  temperature_c: 8,
  dewpoint_c: 5,
  humidity_pct: 80,
  wind_speed_ms: 3,
  wind_gust_ms: null,
  wind_dir_deg: 180,
  precip_probability_pct: 0,
  precip_mm: 0,
  sky_cover_pct: 50,
  ...over,
});

describe("condition icons (TASK-0067)", () => {
  it.each(cases.cases as [string, WeatherIconName][])(
    "%j maps like forecasts/periods.py: %s",
    (text, name) => {
      expect(conditionFromText(text)).toBe(name);
    },
  );

  it("every icon name is reachable from the shared cases, and null text is cloudy", () => {
    expect(new Set((cases.cases as [string, string][]).map((c) => c[1]))).toEqual(new Set(ALL));
    expect(conditionFromText(null)).toBe("cloudy");
    expect(conditionFromText(undefined)).toBe("cloudy");
  });

  it.each([
    [{ sky_cover_pct: 0 }, "clear"],
    [{ sky_cover_pct: 24 }, "clear"],
    [{ sky_cover_pct: 25 }, "partly"],
    [{ sky_cover_pct: 69 }, "partly"],
    [{ sky_cover_pct: 70 }, "cloudy"],
    [{ sky_cover_pct: null }, "cloudy"],
    [{ precip_probability_pct: 39 }, "partly"],
    [{ precip_probability_pct: 40 }, "rain"],
    [{ precip_mm: 0.24 }, "partly"],
    [{ precip_mm: 0.25 }, "drizzle"],
    [{ precip_mm: 0.49 }, "drizzle"],
    [{ precip_mm: 0.5 }, "rain"],
    [{ precip_mm: 3.99 }, "rain"],
    [{ precip_mm: 4 }, "heavy-rain"],
    [{ precip_mm: 1, temperature_c: 1.5 }, "sleet"],
    [{ precip_mm: 1, temperature_c: 1.6 }, "rain"],
    [{ precip_mm: 1, temperature_c: 0 }, "snow"],
    [{ precip_mm: 1, temperature_c: null }, "rain"],
    [{ precip_probability_pct: 60, precip_mm: null }, "rain"],
  ] as [Partial<ForecastHour>, WeatherIconName][])("hour %j is %s", (over, name) => {
    expect(conditionFromHour(hour(over))).toBe(name);
  });
});
