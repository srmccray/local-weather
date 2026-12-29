import { describe, expect, it } from "vitest";
import type { ForecastDay, ForecastHour } from "../api/readModels";
import {
  adjustment,
  daysAsNws,
  hoursAsNws,
  inUse,
  loadForecastChoice,
  saveForecastChoice,
  sourceLine,
  sourceLines,
  type SelectionEntry,
} from "./selection";

function memory(): Storage {
  const data = new Map<string, string>();
  return {
    getItem: (k) => data.get(k) ?? null,
    setItem: (k, v) => void data.set(k, v),
    removeItem: (k) => void data.delete(k),
    clear: () => data.clear(),
    key: () => null,
    length: 0,
  };
}

const hour = (extra: Partial<ForecastHour> = {}): ForecastHour => ({
  valid_at: "2027-01-20T12:00:00Z",
  temperature_c: 5.5,
  dewpoint_c: 2,
  humidity_pct: 80,
  wind_speed_ms: 3,
  wind_gust_ms: null,
  wind_dir_deg: 180,
  precip_probability_pct: 40,
  precip_mm: 0.2,
  sky_cover_pct: 90,
  ...extra,
});

const entry = (extra: Partial<SelectionEntry> = {}): SelectionEntry => ({
  variable: "temperature",
  source: "open-meteo",
  model: "ecmwf_ifs025",
  bias_c: 0.5,
  reason: "best over the last 90 days",
  fallback: false,
  filled_hours: 0,
  stale: false,
  ...extra,
});

describe("the Forecast setting", () => {
  it("defaults to Best and remembers NWS on this device", () => {
    const s = memory();
    expect(loadForecastChoice(s)).toBe("best");
    saveForecastChoice("nws", s);
    expect(loadForecastChoice(s)).toBe("nws");
    saveForecastChoice("best", s);
    expect(loadForecastChoice(s)).toBe("best");
  });
});

describe("NWS values", () => {
  it("swap in NWS's own temperature and rain chance, and keep everything else", () => {
    const [got] = hoursAsNws([hour({ temperature_nws_c: 6.2, precip_probability_nws_pct: 20 })]);
    expect(got).toMatchObject({ temperature_c: 6.2, precip_probability_pct: 20, dewpoint_c: 2 });
  });

  it("keep a missing NWS value missing, and an older document as it is", () => {
    const [nulls] = hoursAsNws([hour({ temperature_nws_c: null, precip_probability_nws_pct: 20 })]);
    expect(nulls?.temperature_c).toBeNull();
    const [old] = hoursAsNws([hour()]);
    expect(old).toMatchObject({ temperature_c: 5.5, precip_probability_pct: 40 });
  });

  it("swap the days' high, low and rain chance", () => {
    const day: ForecastDay = {
      day: "2027-01-20",
      temperature_min_c: 1,
      temperature_max_c: 8,
      precip_mm: 2,
      precip_probability_max_pct: 70,
      temperature_min_nws_c: 2,
      temperature_max_nws_c: 9,
      precip_probability_max_nws_pct: 60,
      day_period: null,
      night_period: null,
    };
    expect(daysAsNws([day])[0]).toMatchObject({
      temperature_min_c: 2,
      temperature_max_c: 9,
      precip_probability_max_pct: 60,
      precip_mm: 2,
    });
  });
});

describe("where the forecast comes from", () => {
  it("states the adjustment as the change to the source's values", () => {
    expect(adjustment(0.5, "US")).toBe("−0.9°F");
    expect(adjustment(0.5, "Metric")).toBe("−0.5°C");
    expect(adjustment(-1.2, "Metric")).toBe("+1.2°C");
  });

  it("names the chosen source, the reason and the adjustment", () => {
    expect(sourceLine(entry(), "best", "US")).toBe(
      "Temperature from ECMWF, best over the last 90 days, adjusted −0.9°F",
    );
    expect(sourceLine(entry({ bias_c: 0 }), "best", "US")).toBe(
      "Temperature from ECMWF, best over the last 90 days",
    );
  });

  it("says why NWS is used", () => {
    const fallback = entry({
      source: "nws",
      model: "gridpoint",
      bias_c: 0,
      fallback: true,
      reason: "3 of 14 days scored",
    });
    expect(sourceLine(fallback, "best", "US")).toBe("Temperature from NWS: 3 of 14 days scored");
    expect(sourceLine(entry({ stale: true }), "best", "US")).toBe(
      "Temperature from NWS for now: ECMWF is out of date",
    );
    expect(sourceLine(entry(), "nws", "US")).toBe(
      "Temperature from NWS, as chosen in the profile menu",
    );
  });

  it("shows temperature always and rain chance only when another source is in use", () => {
    const rainNws = entry({
      variable: "rain_chance",
      source: "nws",
      model: "gridpoint",
      bias_c: 0,
      fallback: true,
      reason: "3 of 14 days scored",
    });
    const rainHrrr = entry({ variable: "rain_chance", model: "gfs_hrrr", bias_c: 0 });
    expect(sourceLines([entry(), rainNws], "best", "Metric")).toEqual([
      "Temperature from ECMWF, best over the last 90 days, adjusted −0.5°C",
    ]);
    expect(sourceLines([entry(), rainHrrr], "best", "Metric")).toHaveLength(2);
    expect(sourceLines([entry(), rainHrrr], "nws", "Metric")).toEqual([
      "Temperature from NWS, as chosen in the profile menu",
    ]);
    expect(sourceLines(undefined, "best", "US")).toEqual([]);
    expect(inUse(rainHrrr, "best")).toBe(true);
    expect(inUse(rainHrrr, "nws")).toBe(false);
  });
});
