import type { Page } from "./test";
import { everything, signedIn } from "./models";

const H = 3_600_000;
const at = new Date().toISOString();

export const STATIONS = [
  {
    station: "KPAE",
    kind: "observations",
    first: at,
    last: at,
    n: 400,
    variables: ["temperature_c", "wind_gust_ms", "wind_speed_ms"],
  },
  {
    station: "KNUW",
    kind: "observations",
    first: at,
    last: at,
    n: 300,
    variables: ["temperature_c", "wind_gust_ms"],
  },
  {
    station: "era5",
    kind: "daily",
    first: "1940-01-01T00:00:00Z",
    last: at,
    n: 31766,
    variables: ["daily.tmax_c"],
  },
];

/** 365 daily highs for a year: cool winters, warm Augusts, and Feb 3 missing. */
function dailyFor(url: URL) {
  const from = Date.parse(url.searchParams.get("from") ?? at);
  const year = new Date(from).getUTCFullYear();
  const points = [];
  for (let t = Date.UTC(year, 0, 1); t < Date.UTC(year + 1, 0, 1); t += 86_400_000) {
    const d = new Date(t);
    if (d.getUTCMonth() === 1 && d.getUTCDate() === 3) continue;
    const day = (t - Date.UTC(year, 0, 1)) / 86_400_000;
    points.push({
      t: d.toISOString(),
      v: Math.round(12 - 9 * Math.cos((2 * Math.PI * (day - 15)) / 365)),
    });
  }
  return {
    variable: url.searchParams.get("variable"),
    unit: "°C",
    kind: "daily",
    start: new Date(Date.UTC(year, 0, 1)).toISOString(),
    end: new Date(Date.UTC(year, 11, 31, 23, 59, 59)).toISOString(),
    buckets: 400,
    series: [{ station: url.searchParams.get("station"), n: points.length, points, buckets: null }],
  };
}

/** The stored row behind a point, as the redacted API returns it. */
export function recordFor(url: URL) {
  const when = url.searchParams.get("at") ?? at;
  return {
    source: `nws:${url.searchParams.get("station")}`,
    station: url.searchParams.get("station"),
    observed_at: when,
    kind: "observed",
    fetched_at: new Date(Date.parse(when) + 60 * 60_000).toISOString(),
    revision: 2,
    qc: { temperature_c: "V" },
    values: { temperature_c: 5.2, humidity_pct: 88, wind_speed_ms: null },
    run: {
      id: 812,
      provider: "nws-observations",
      started_at: new Date(Date.parse(when) + 59 * 60_000).toISOString(),
      finished_at: null,
      status: "succeeded",
      rows_inserted: 12,
      rows_updated: 3,
    },
    archived: {
      key: "raw/nws/2026/12/20/20261220T060001.000000Z.json.gz",
      url: "https://api.weather.gov/stations/KPAE/observations?start=2026-12-19T06:00:00Z",
      fetched_at: when,
      payload: {
        type: "Feature",
        properties: { forecastPoint: "https://api.weather.gov/points/48.09,-122.58" },
      },
    },
  };
}

/** 10 calm hours, 30 from the SSW in the 4-8 m/s bin, 5 from the north. */
export function roseFor(url: URL) {
  const names = [
    "N",
    "NNE",
    "NE",
    "ENE",
    "E",
    "ESE",
    "SE",
    "SSE",
    "S",
    "SSW",
    "SW",
    "WSW",
    "W",
    "WNW",
    "NW",
    "NNW",
  ];
  return {
    station: url.searchParams.get("station"),
    start: url.searchParams.get("from"),
    end: url.searchParams.get("to"),
    hours: 45,
    calm: 10,
    variable: 0,
    bins_ms: [0.5, 4, 8, 13],
    sectors: names.map((sector, i) => ({
      sector,
      deg: i * 22.5,
      hours: sector === "SSW" ? [0, 30, 0, 0] : sector === "N" ? [2, 3, 0, 0] : [0, 0, 0, 0],
    })),
  };
}

/** 40 buckets per station across the requested range, a different wave per station. */
export function seriesFor(url: URL) {
  if (url.searchParams.get("variable")?.startsWith("daily.")) return dailyFor(url);
  const from = Date.parse(url.searchParams.get("from") ?? at);
  const to = Date.parse(url.searchParams.get("to") ?? at);
  const stations = url.searchParams.getAll("station");
  const n = 40;
  const width = (to - from) / n;
  // A day or less: raw points, which open stored records (TASK-0079).
  if (to - from <= 25 * 3_600_000) {
    return {
      variable: url.searchParams.get("variable"),
      unit: "°C",
      kind: "observations",
      start: new Date(from).toISOString(),
      end: new Date(to).toISOString(),
      buckets: Number(url.searchParams.get("buckets") ?? 300),
      series: stations.map((station, k) => ({
        station,
        n: 24,
        buckets: null,
        points: Array.from({ length: 24 }, (_, i) => ({
          t: new Date(
            Math.floor(from / 3_600_000) * 3_600_000 + (i + 1) * 3_600_000 - 7 * 60_000,
          ).toISOString(),
          v: 5 + Math.sin(i / 3) + k,
        })),
      })),
    };
  }
  return {
    variable: url.searchParams.get("variable"),
    unit: url.searchParams.get("variable")?.endsWith("_ms") ? "m/s" : "°C",
    kind: "observations",
    start: new Date(from).toISOString(),
    end: new Date(to).toISOString(),
    buckets: Number(url.searchParams.get("buckets") ?? 300),
    series: stations.map((station, k) => ({
      station,
      n: n * 10,
      points: null,
      buckets: Array.from({ length: n }, (_, i) => {
        const mean = 6 + 3 * Math.sin(i / 4 + k) + k;
        return {
          t: new Date(from + i * width).toISOString(),
          min: mean - 1,
          max: mean + 1.5,
          mean,
          first: mean,
          last: mean,
          n: 10,
        };
      }),
    })),
  };
}

/** nws-observations failed 3 runs in a row, then recovered on the :05 catch-up and on a retry;
 * open-meteo missed one slot; one run was late. */
function nwsCounts(h: number): Record<string, number> {
  if (h >= 5 && h <= 7) return { failed: 1 };
  if (h === 8) return { failed: 1, succeeded: 1 };
  if (h === 9) return { recovered: 1 };
  return { succeeded: 1 };
}

export function coverageFor(url: URL) {
  const from = Math.floor(Date.parse(url.searchParams.get("from") ?? at) / H) * H;
  const to = Date.parse(url.searchParams.get("to") ?? at);
  const hours = Math.floor((to - from) / H);
  const t = (h: number) => new Date(from + h * H).toISOString();
  const nws = Array.from({ length: hours }, (_, h) => ({
    t: t(h),
    counts: nwsCounts(h),
    late: 0,
    missed: false,
  }));
  return {
    start: new Date(from).toISOString(),
    end: new Date(to).toISOString(),
    providers: [
      { provider: "nws-observations", cadence_h: 1, hours: nws },
      {
        provider: "open-meteo",
        cadence_h: 3,
        hours: [
          { t: t(2), counts: { succeeded: 1 }, late: 0, missed: false },
          { t: t(5), counts: {}, late: 0, missed: true },
          { t: t(8), counts: { succeeded: 1 }, late: 1, missed: false },
        ],
      },
      { provider: "coops-tides", cadence_h: 24, hours: [] },
    ],
  };
}

/** The signed-in app with the explorer's API stubbed (no live backend, ADR-0020). */
export async function explorer(page: Page) {
  await signedIn(page, everything(-120));
  await page.route("**/api/v1/stations", (route) => route.fulfill({ json: STATIONS }));
  await page.route("**/api/v1/series?**", (route) =>
    route.fulfill({ json: seriesFor(new URL(route.request().url())) }),
  );
  await page.route("**/api/v1/records?**", (route) =>
    route.fulfill({ json: recordFor(new URL(route.request().url())) }),
  );
  await page.route("**/api/v1/export.csv?**", (route) =>
    route.fulfill({
      body: "time,station,variable,value,unit\n",
      headers: {
        "content-type": "text/csv; charset=utf-8",
        "content-disposition": 'attachment; filename="temperature_c.csv"',
      },
    }),
  );
  await page.route("**/api/v1/wind-rose?**", (route) =>
    route.fulfill({ json: roseFor(new URL(route.request().url())) }),
  );
  await page.route("**/api/v1/coverage?**", (route) =>
    route.fulfill({ json: coverageFor(new URL(route.request().url())) }),
  );
}
