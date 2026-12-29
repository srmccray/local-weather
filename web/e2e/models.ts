import AxeBuilder from "@axe-core/playwright";
import type { Page } from "./test";
import { settled } from "./settle";
import { rankedVerification } from "../src/verification/fixture";
import recordedIndex from "../src/radar/weather-maps.fixture.json" with { type: "json" };
import { gardenFixture } from "../src/garden/fixture";
import { nowcastFixture } from "../src/nowcast/fixture";

// Read models for the signed-in dashboard against stubbed data: no live identity-service,
// database or providers (ADR-0020). They are served the way the edge serves them.
export const owner = { sub: "usr_owner", email: "owner@example.com" };

export function nowJson(minutesOld: number) {
  const now = Date.now();
  return {
    schema: 1,
    generated_at: new Date(now).toISOString(),
    location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
    sources: [],
    primary: "K0S9",
    station_names: { K0S9: "Port Townsend" },
    stations: {
      K0S9: {
        source: "nws:K0S9",
        station: "K0S9",
        observed_at: new Date(now - minutesOld * 60_000).toISOString(),
        temperature_c: 8.3,
        dewpoint_c: 5,
        humidity_pct: 80,
        wind_speed_ms: 4,
        wind_gust_ms: 9,
        wind_dir_deg: 200,
        pressure_hpa: 1005,
        sea_level_pressure_hpa: 1006,
        visibility_m: 16000,
        precip_last_hour_mm: null,
        description: "Light Rain",
        qc: {},
        revision: 1,
      },
    },
    today: {
      high_c: 9,
      low_c: 4,
      precip_mm: null,
      pressure_tendency_hpa: 0.4,
      pressure_trend: "steady",
    },
  };
}

/** An empty 512 px image standing in for every RainViewer tile. */
const BLANK_TILE = '<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512"/>';

/** The recorded RainViewer index with its 13 frames moved to end ``newestAgo`` minutes ago. */
export function radarIndex(newestAgo = 5) {
  const past = recordedIndex.radar.past;
  const shift = Math.floor(Date.now() / 1000) - newestAgo * 60 - past[past.length - 1].time;
  return {
    ...recordedIndex,
    radar: { ...recordedIndex.radar, past: past.map((f) => ({ ...f, time: f.time + shift })) },
  };
}

export type RadarRequest = { url: string; referer: string | undefined };

/** Serve RainViewer from fixtures (ADR-0020); ``requests`` records every tile asked for. */
export async function stubRadar(page: Page, index: unknown = radarIndex()) {
  const requests: RadarRequest[] = [];
  await page.route("https://api.rainviewer.com/**", (route) =>
    index === null
      ? route.fulfill({ status: 503, body: "" })
      : route.fulfill({ json: index, headers: { "Access-Control-Allow-Origin": "*" } }),
  );
  await page.route("https://tilecache.rainviewer.com/**", (route) => {
    const request = route.request();
    requests.push({ url: request.url(), referer: request.headers()["referer"] });
    return route.fulfill({ body: BLANK_TILE, contentType: "image/svg+xml" });
  });
  return requests;
}

export async function signedIn(page: Page, models: Record<string, unknown>, radar?: unknown) {
  const tiles = await stubRadar(page, radar === undefined ? radarIndex() : radar);
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: owner }));
  await page.route("**/data/*.json", (route) => {
    const name = new URL(route.request().url()).pathname.split("/").pop() ?? "";
    return name in models
      ? route.fulfill({ json: models[name] })
      : route.fulfill({ status: 404, body: "" });
  });
  return tiles;
}

export function hourlyJson() {
  const start = Math.floor(Date.now() / 3_600_000) * 3_600_000;
  return {
    schema: 1,
    generated_at: new Date().toISOString(),
    location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
    sources: [],
    station: "K0S9",
    observations: [],
    forecast: null,
    hours: Array.from({ length: 48 }, (_, i) => ({
      valid_at: new Date(start + i * 3_600_000).toISOString(),
      temperature_c: 5 + (i % 6),
      dewpoint_c: 3,
      humidity_pct: 80,
      wind_speed_ms: 5.4,
      wind_gust_ms: 9,
      wind_dir_deg: 180,
      precip_probability_pct: i >= 8 && i < 12 ? 70 : 10,
      precip_mm: i === 8 ? 3 : 0,
      sky_cover_pct: 90,
    })),
  };
}

/** One almanac day whose civil dusk was ``minutesAgo`` minutes before now. */
export function almanacJson(duskMinutesAgo: number) {
  const now = Date.now();
  const dusk = now - duskMinutesAgo * 60_000;
  const at = (offsetMin: number) => new Date(dusk + offsetMin * 60_000).toISOString();
  return {
    schema: 1,
    generated_at: new Date(now).toISOString(),
    location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
    sources: [],
    days: [
      {
        date: "2026-12-25",
        sun: {
          civil_dawn: at(-576),
          sunrise: at(-538),
          solar_noon: at(-287),
          sunset: at(-36),
          civil_dusk: at(0),
          golden_morning: { start: at(-561), end: at(-485) },
          golden_evening: { start: at(-90), end: at(-14) },
          day_length_s: 30120,
          day_length_change_s: 21,
        },
        moon: {
          name: "Waxing Gibbous",
          illumination: 0.92,
          age_days: 12.1,
          moonrise: at(-200),
          moonset: at(-500),
        },
      },
    ],
    next_phases: {
      new: at(60 * 24 * 13),
      first_quarter: at(60 * 24 * 21),
      full: at(60 * 24 * 2),
      last_quarter: at(60 * 24 * 6),
    },
  };
}

export function dailyJson() {
  const fToC = (f: number) => ((f - 32) * 5) / 9;
  const today = new Date().toISOString().slice(0, 10);
  const lows = [34, 36, 41, 38, 35, 37, 39];
  const highs = [44, 46, 52, 49, 45, 47, 48];
  const part = (name: string, detailed: string) => ({
    name,
    short: "Light Rain",
    detailed,
    icon: "rain",
    pop: 70,
  });
  return {
    schema: 1,
    generated_at: new Date().toISOString(),
    location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
    sources: [],
    forecast: null,
    periods: [],
    days: lows.map((low, i) => {
      const day = new Date(Date.parse(`${today}T12:00:00Z`) + i * 86_400_000);
      return {
        day: day.toISOString().slice(0, 10),
        temperature_min_c: fToC(low),
        temperature_max_c: fToC(highs[i]),
        precip_mm: 2,
        precip_probability_max_pct: 70,
        day_period: part("Today", "Rain, mainly after 10am. High near 44."),
        night_period: part("Tonight", "Rain likely. Low around 36."),
      };
    }),
  };
}

export function alertsJson() {
  return {
    schema: 1,
    generated_at: new Date().toISOString(),
    location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
    sources: [],
    digest: "d",
    alerts: [
      {
        id: "urn:oid:1",
        event: "Coastal Flood Advisory",
        severity: "Minor",
        urgency: "Expected",
        certainty: "Likely",
        message_type: "Alert",
        headline: "Coastal Flood Advisory issued December 25 until December 26",
        description: "* WHAT...Minor coastal flooding.",
        instruction: "Avoid driving through flooded roads.",
        area: "Admiralty Inlet",
        zones: ["WAZ558"],
        references: [],
        sent: new Date().toISOString(),
        onset: null,
        ends: null,
        expires: null,
      },
    ],
  };
}

export const everything = (duskAgo: number) => ({
  "now.json": nowJson(185),
  "almanac.json": almanacJson(duskAgo),
  "hourly.json": hourlyJson(),
  "daily.json": dailyJson(),
  "alerts.json": alertsJson(),
  "tides.json": tidesJson(),
  "marine.json": marineJson(),
  "history.json": historyJson(),
  "climate.json": climateJson(),
  "verification.json": {
    schema: 1,
    generated_at: new Date().toISOString(),
    ...rankedVerification(),
  },
  "garden.json": { schema: 1, generated_at: new Date().toISOString(), ...gardenFixture() },
  "planner.json": plannerJson(),
  "nowcast.json": { schema: 1, generated_at: new Date().toISOString(), ...nowcastFixture() },
});

/** The UTC instant of `hour`:00 in Los Angeles on the calendar date `day` (DST-safe). */
export function laInstant(day: string, hour: number): string {
  const guess = Date.parse(`${day}T${String(hour).padStart(2, "0")}:00:00Z`) + 8 * 3_600_000;
  const shown = Number(
    new Intl.DateTimeFormat("en-US", {
      hour: "numeric",
      hourCycle: "h23",
      timeZone: "America/Los_Angeles",
    }).format(new Date(guess)),
  );
  return new Date(guess - ((shown - hour + 24) % 24) * 3_600_000).toISOString();
}

/** Painting on the fixture's second day 11 AM-4 PM; mowing that day 1-3 PM; no kayaking. */
export function plannerJson() {
  const second = dailyJson().days[1].day;
  const window = (start: number, end: number, reason: string) => ({
    start: laInstant(second, start),
    end: laInstant(second, end),
    hours: end - start,
    ends_because: reason,
  });
  return {
    schema: 1,
    generated_at: new Date().toISOString(),
    horizon: new Date(Date.now() + 7 * 86_400_000).toISOString(),
    activities: [
      {
        name: "mow",
        label: "Mowing",
        min_hours: 2,
        windows: [window(13, 15, "rain")],
        none_because: null,
      },
      {
        name: "paint",
        label: "Painting",
        min_hours: 4,
        windows: [window(11, 16, "dark")],
        none_because: null,
      },
      {
        name: "kayak",
        label: "Kayaking",
        min_hours: 2,
        windows: [],
        none_because: "small craft advisory",
      },
    ],
  };
}

export function tidesJson() {
  const now = Date.now();
  const at = (h: number) => new Date(now + h * 3_600_000).toISOString();
  return {
    schema: 1,
    generated_at: new Date(now).toISOString(),
    location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
    sources: [],
    station: "9447883",
    king_threshold_m: 3.964,
    extremes: [
      { time: at(-4), height_m: 1.0, kind: "low", king: false },
      { time: at(3.4), height_m: 4.154, kind: "high", king: true },
      { time: at(12.5), height_m: -0.5, kind: "low", king: false },
      { time: at(19), height_m: 3.1, kind: "high", king: false },
      { time: at(25), height_m: 0.4, kind: "low", king: false },
      { time: at(28), height_m: 4.09, kind: "high", king: true },
      { time: at(37), height_m: -0.4, kind: "low", king: false },
      { time: at(43), height_m: 3.0, kind: "high", king: false },
    ],
    water_level: {
      station: "9444900",
      latest: { time: at(-0.2), observed_m: 2.27, predicted_m: 2.0, surge_m: 0.27 },
      series: [],
    },
  };
}

export async function blocking(page: Page) {
  await settled(page);
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa"]).analyze();
  return results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
}

export function marineJson(alerts: unknown[] = []) {
  const now = Date.now();
  const hour = Math.floor(now / 3_600_000) * 3_600_000;
  const wind = { min_ms: 5.14, max_ms: 7.72, gust_ms: null };
  const zone = (id: string, name: string, text: string, w: object, v: object) => ({
    zone: id,
    name,
    issued_at: new Date(now - 30 * 60_000).toISOString(),
    periods: [{ number: 1, name: "Tonight", text, wind: { ...wind, ...w }, waves: v }],
  });
  return {
    schema: 1,
    generated_at: new Date(now).toISOString(),
    location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
    sources: [],
    zones: [
      zone(
        "PZZ133",
        "Northern Inland Waters (Saratoga Passage)",
        "SE wind 10 to 15 kt. Waves around 2 ft or less.",
        { direction: "SE", min_kt: 10, max_kt: 15, gust_kt: null },
        { min_ft: 0, max_ft: 2, min_m: 0, max_m: 0.61 },
      ),
      zone(
        "PZZ134",
        "Admiralty Inlet",
        "S wind 25 to 35 kt with gusts up to 45 kt. Waves 3 to 4 ft.",
        { direction: "S", min_kt: 25, max_kt: 35, gust_kt: 45 },
        { min_ft: 3, max_ft: 4, min_m: 0.91, max_m: 1.22 },
      ),
    ],
    hours: Array.from({ length: 24 }, (_, i) => ({
      time: new Date(hour + i * 3_600_000).toISOString(),
      wave_height_m: 0.3 + i / 50,
      wave_period_s: 3,
      wave_dir_deg: 150,
      sst_c: 9,
      kind: "model",
    })),
    alerts,
  };
}

export function historyJson() {
  const today = new Date();
  const era5 = { source: "era5", station: "era5:48.25,-122.50", kind: "modelled" };
  const knuw = { source: "nws-observed", station: "KNUW", kind: "observed" };
  const days = Array.from({ length: 366 }, (_, i) => {
    const date = new Date(today.getTime() - (365 - i) * 86_400_000).toISOString().slice(0, 10);
    const anomaly = Math.round(Math.sin(i / 9) * 60) / 10;
    const missing = i > 355 && i < 361;
    return {
      date,
      tmax_c: missing ? null : 9 + anomaly,
      tmin_c: missing ? null : 3 + anomaly,
      tmean_c: null,
      precip_mm: missing ? null : i % 4 === 0 ? (i % 30) + 0.5 : 0,
      gust_ms: missing ? null : 11,
      hdd: missing ? null : 20,
      cdd: missing ? null : 0,
      normal_tmax_c: 9,
      normal_tmin_c: 3,
      normal_precip_mm: 4,
      anomaly_c: missing ? null : anomaly,
      sources: {
        temperature: missing ? null : i === 365 ? knuw : era5,
        precip: missing ? null : era5,
      },
    };
  });
  return {
    schema: 1,
    generated_at: today.toISOString(),
    location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
    sources: [],
    days,
    // Five hollow days, three of them past the ERA5 lag: the caption warns (TASK-0051).
    coverage: {
      missing: days.filter((d) => d.sources.temperature === null).map((d) => d.date),
      overdue: days.slice(356, 359).map((d) => d.date),
      era5_through: days[355].date,
    },
  };
}

const fToC = (deg: number) => ((deg - 32) * 5) / 9;

export function climateJson(observedHighF = 52, newRecord: "high" | "low" | null = null) {
  const days = historyJson().days;
  const today = days[days.length - 1].date;
  return {
    schema: 1,
    generated_at: new Date().toISOString(),
    location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
    sources: [],
    date: today,
    station: { id: "USC00451783", name: "Coupeville", period: "1895–2020" },
    normal: { tmax_c: fToC(46), tmin_c: fToC(36), precip_mm: 5 },
    records: {
      high: { value_c: fToC(55), year: 1934, tied: false },
      low: { value_c: fToC(12), year: 1990, tied: false },
      years: 124,
    },
    observed: { tmax_c: fToC(observedHighF), tmin_c: fToC(38), station: "KNUW" },
    departure_high_c: fToC(observedHighF) - fToC(46),
    departure_low_c: fToC(38) - fToC(36),
    new_record: newRecord,
    month: days.filter((d) => d.date.slice(0, 7) === today.slice(0, 7)),
    water_year: {
      water_year: 2027,
      start: "2026-10-01",
      through: today,
      series: Array.from({ length: 85 }, (_, i) => ({
        date: `d${i}`,
        cumulative_mm: 4.24 * (i + 1),
        normal_mm: 3.53 * (i + 1),
        source: "cocorahs-greenbank",
      })),
      total_mm: 360.68,
      normal_to_date_mm: 300.05,
      percent_of_normal: 120,
      missing_days: 0,
      sources: { "cocorahs-greenbank": 85 },
      context: {
        wettest: { water_year: 1997, total_mm: 1016 },
        driest: { water_year: 1929, total_mm: 241 },
        rank: 3,
        of: 101,
        first_year: 1896,
        last_year: 2020,
      },
    },
  };
}
