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
    variables: ["temperature_c", "wind_gust_ms"],
  },
  {
    station: "KNUW",
    kind: "observations",
    first: at,
    last: at,
    n: 300,
    variables: ["temperature_c", "wind_gust_ms"],
  },
  { station: "era5", kind: "daily", first: at, last: at, n: 365, variables: ["daily.tmax_c"] },
];

/** 40 buckets per station across the requested range, a different wave per station. */
export function seriesFor(url: URL) {
  const from = Date.parse(url.searchParams.get("from") ?? at);
  const to = Date.parse(url.searchParams.get("to") ?? at);
  const stations = url.searchParams.getAll("station");
  const n = 40;
  const width = (to - from) / n;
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

/** nws-observations failed 3 runs in a row; open-meteo missed one slot; one run was late. */
export function coverageFor(url: URL) {
  const from = Math.floor(Date.parse(url.searchParams.get("from") ?? at) / H) * H;
  const to = Date.parse(url.searchParams.get("to") ?? at);
  const hours = Math.floor((to - from) / H);
  const t = (h: number) => new Date(from + h * H).toISOString();
  const nws = Array.from({ length: hours }, (_, h) => ({
    t: t(h),
    counts: h >= 5 && h <= 7 ? { failed: 1 } : { succeeded: 1 },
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
  await page.route("**/api/v1/coverage?**", (route) =>
    route.fulfill({ json: coverageFor(new URL(route.request().url())) }),
  );
}
