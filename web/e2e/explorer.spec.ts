import { openProfile } from "./menus";
import { blocking, everything, signedIn } from "./models";
import { expect, test, type Page } from "./test";

const at = new Date().toISOString();
const STATIONS = [
  {
    station: "KPAE",
    kind: "observations",
    first: at,
    last: at,
    n: 40,
    variables: ["temperature_c", "wind_gust_ms"],
  },
  {
    station: "KNUW",
    kind: "observations",
    first: at,
    last: at,
    n: 30,
    variables: ["temperature_c", "wind_gust_ms"],
  },
  { station: "era5", kind: "daily", first: at, last: at, n: 365, variables: ["daily.tmax_c"] },
];

async function explorer(page: Page) {
  await signedIn(page, everything(-120));
  await page.route("**/api/v1/stations", (route) => route.fulfill({ json: STATIONS }));
}

test.describe("US-0076 the Data page", () => {
  for (const scheme of ["light", "dark"] as const) {
    test(`opens on demand from the profile menu and passes WCAG AA (${scheme})`, async ({
      page,
    }) => {
      await page.emulateMedia({ colorScheme: scheme });
      await explorer(page);
      const chunks: string[] = [];
      page.on("request", (r) => r.resourceType() === "script" && chunks.push(r.url()));
      await page.goto("/");
      await expect(page.locator("main.dashboard")).toBeVisible();
      const before = chunks.length;
      await openProfile(page);
      await page.getByRole("link", { name: "Data explorer" }).click();
      await expect(page).toHaveURL(/\/#\/explore\?v=temperature_c&s=KPAE&r=7d$/);
      await expect(page.getByRole("heading", { name: "Data explorer" })).toBeVisible();
      expect(chunks.length).toBeGreaterThan(before);
      await expect(page.locator("main.dashboard")).toHaveCount(0);
      expect(await blocking(page)).toEqual([]);
      await page.goBack();
      await expect(page.locator("main.dashboard")).toBeVisible();
      await expect(page.getByRole("heading", { name: "Data explorer" })).toHaveCount(0);
    });
  }

  test("a view survives a reload", async ({ page }) => {
    await explorer(page);
    await page.goto("/#/explore?v=wind_gust_ms&s=KPAE,KNUW&r=7d");
    await expect(page.getByRole("checkbox", { name: "KNUW" })).toBeChecked();
    await page.getByRole("button", { name: "30 d" }).click();
    await expect(page).toHaveURL(/r=30d$/);
    await page.reload();
    await expect(page.getByRole("combobox", { name: "Variable" })).toHaveValue("wind_gust_ms");
    await expect(page.getByRole("checkbox", { name: "KPAE" })).toBeChecked();
    await expect(page.getByRole("checkbox", { name: "KNUW" })).toBeChecked();
    await expect(page.getByRole("button", { name: "30 d" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    await page.getByRole("link", { name: "← Dashboard" }).click();
    await expect(page.locator("main.dashboard")).toBeVisible();
  });
});
