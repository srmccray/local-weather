import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

// The signed-in dashboard against stubbed read models: no live identity-service, no
// database, no providers (ADR-0020). Read models are served the way the edge serves them.
const owner = { sub: "usr_owner", email: "owner@example.com" };

function nowJson(minutesOld: number) {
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

export async function signedIn(page: Page, models: Record<string, unknown>) {
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: owner }));
  await page.route("**/data/*.json", (route) => {
    const name = new URL(route.request().url()).pathname.split("/").pop() ?? "";
    return name in models
      ? route.fulfill({ json: models[name] })
      : route.fulfill({ status: 404, body: "" });
  });
}

/** One almanac day whose civil dusk was ``minutesAgo`` minutes before now. */
function almanacJson(duskMinutesAgo: number) {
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
        moon: { name: "Waxing Gibbous", illumination: 0.92, age_days: 12.1 },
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

async function blocking(page: Page) {
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa"]).analyze();
  return results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
}

test.describe("US-0017 hero", () => {
  test("shows the latest observation with provenance", async ({ page }) => {
    await signedIn(page, { "now.json": nowJson(12) });
    await page.goto("/");
    await expect(page.getByLabel("Temperature 47°F")).toBeVisible();
    await expect(page.locator(".freshness-chip")).toContainText("12 min ago · Port Townsend");
  });

  test("flags stale data and keeps Metric after a reload", async ({ page }) => {
    await signedIn(page, { "now.json": nowJson(185) });
    await page.goto("/");
    await expect(page.locator(".freshness-chip")).toHaveAttribute("data-state", "stale");
    await page.getByRole("button", { name: "Metric" }).click();
    await page.reload();
    await expect(page.getByLabel("Temperature 8°C")).toBeVisible();
  });

  for (const [scheme, duskAgo] of [
    ["light", -120],
    ["dark", 10],
  ] as const) {
    test(`the dashboard passes WCAG AA checks (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      await signedIn(page, { "now.json": nowJson(185), "almanac.json": almanacJson(duskAgo) });
      await page.goto("/");
      await expect(page.getByLabel("Temperature 47°F")).toBeVisible();
      await expect(page.getByText("Waxing Gibbous")).toBeVisible();
      expect(await blocking(page)).toEqual([]);
    });
  }
});

test.describe("US-0022 sky and theme", () => {
  test("the theme follows the real sunset", async ({ page }) => {
    await signedIn(page, { "now.json": nowJson(5), "almanac.json": almanacJson(10) });
    await page.goto("/");
    await expect(page.locator("html")).toHaveAttribute("data-theme", "night");
    await page.getByRole("button", { name: "Day" }).click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "day");
  });

  test("daylight uses the day theme under System", async ({ page }) => {
    await signedIn(page, { "now.json": nowJson(5), "almanac.json": almanacJson(-120) });
    await page.goto("/");
    await expect(page.locator("html")).toHaveAttribute("data-theme", "day");
    await expect(page.getByRole("heading", { name: "Sun and moon" })).toBeVisible();
  });
});
