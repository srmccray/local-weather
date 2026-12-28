import { openProfile } from "./menus";
import { blocking } from "./models";
import { explorer } from "./explorer-fixtures";
import { expect, test } from "./test";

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

test.describe("US-0077 series and coverage", () => {
  test("three interactions to a chart, with a keyboard brush and a table", async ({ page }) => {
    await explorer(page);
    await page.goto("/#/explore");
    await expect(page.getByRole("checkbox", { name: "KPAE" })).toBeChecked();
    // 1, 2, 3:
    await page.getByRole("combobox", { name: "Variable" }).selectOption("wind_gust_ms");
    await page.getByRole("checkbox", { name: "KNUW" }).check();
    await page.getByRole("button", { name: "30 d" }).click();
    await expect(page).toHaveURL(/v=wind_gust_ms&s=KPAE,KNUW&r=30d$/);
    const panel = page.locator(".explore-panel");
    await expect(panel.locator(".explore-panel-label")).toHaveText("Wind gust (mph)");
    await expect(panel.locator("[data-station]")).toHaveCount(2);
    await expect(panel.locator(".explore-end")).toHaveText(["KPAE", "KNUW"]);
    const table = page.locator(".explore-series .chart-table");
    await table.locator("summary").click();
    await expect(table.getByRole("columnheader")).toHaveText(["Time", "KPAE", "KNUW"]);
    await expect(table.getByRole("row")).toHaveCount(41);

    const brush = page.getByRole("slider", { name: "Shown window" });
    await brush.focus();
    const narrowed = page.waitForRequest((r) => r.url().includes("/api/v1/series?"));
    await page.keyboard.press("Shift+ArrowLeft");
    await narrowed;
    await expect(page).toHaveURL(/b=0-0\.9$/);
    await page.keyboard.press("End");
    await expect(page).toHaveURL(/b=0\.1-1$/);
    await expect(brush).toHaveAttribute("aria-valuenow", "10");
    await panel.locator("svg").focus();
    await page.keyboard.press("ArrowRight");
    await expect(panel.locator(".explore-readout")).toContainText("KPAE");
    expect(await blocking(page)).toEqual([]);
  });

  for (const scheme of ["light", "dark"] as const) {
    test(`a provider failing for 3 runs shows as 3 marked cells (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      await explorer(page);
      await page.goto("/#/explore?v=temperature_c&s=KPAE&r=24h&view=coverage");
      const grid = page.getByRole("grid", { name: /one cell per hour/ });
      const nws = grid.getByRole("row").filter({ hasText: "nws-observations" });
      const failed = nws.locator('[data-status="failed"]');
      await expect(failed).toHaveCount(3);
      await expect(failed).toHaveText(["✕", "✕", "✕"]);
      await expect(grid.locator('[data-status="missed"]')).toHaveCount(1);
      const table = page.locator(".explore-coverage .chart-table");
      await table.locator("summary").click();
      const rows = table.getByRole("row").filter({ hasText: "failed" });
      await expect(rows).toHaveCount(3);
      await expect(rows.first()).toContainText("nws-observations");
      // Arrow keys move one roving cell.
      await nws.getByRole("gridcell").first().focus();
      await page.keyboard.press("ArrowRight");
      await expect(page.locator(":focus")).toHaveAttribute(
        "aria-label",
        /nws-observations, .*: ran/,
      );
      expect(await blocking(page)).toEqual([]);
    });
  }

  test("forced colours keep the glyphs", async ({ page }) => {
    await page.emulateMedia({ forcedColors: "active" });
    await explorer(page);
    await page.goto("/#/explore?v=temperature_c&s=KPAE&r=24h&view=coverage");
    await expect(page.locator('.coverage-grid [data-status="failed"]')).toHaveText(["✕", "✕", "✕"]);
    expect(await blocking(page)).toEqual([]);
  });
});

test.describe("US-0078 calendar and wind rose", () => {
  for (const scheme of ["light", "dark"] as const) {
    test(`any year of history as a calendar (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      await explorer(page);
      await page.goto("/#/explore?v=temperature_c&s=KPAE&r=7d");
      await page.getByRole("button", { name: "Calendar", exact: true }).click();
      await expect(page).toHaveURL(/v=daily\.tmax_c&s=era5/);
      await page.goto(
        "/#/explore?v=daily.tmax_c&s=era5&from=1950-01-01&to=1950-12-31&view=calendar",
      );
      await page.reload();
      await expect(page.locator(".explore-year strong")).toHaveText("1950");
      const days = page.locator(".calendar-day");
      await expect(days).toHaveCount(365);
      await expect(page.locator('.calendar-day[data-bin="none"]')).toHaveCount(1);
      await expect(
        page.getByRole("img", { name: /Daily high at era5 for 1950: 364 days/ }),
      ).toBeVisible();
      const table = page.locator(".explore-calendar .chart-table");
      await table.locator("summary").click();
      await expect(table.getByRole("row")).toHaveCount(365);
      await page.getByRole("button", { name: "1951 →" }).click();
      await expect(page).toHaveURL(/from=1951-01-01&to=1951-12-31/);
      expect(await blocking(page)).toEqual([]);
    });

    test(`the wind rose counts calms apart (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      await explorer(page);
      await page.goto("/#/explore?v=temperature_c&s=KPAE&r=30d");
      await page.getByRole("button", { name: "Wind rose" }).click();
      await expect(page).toHaveURL(/v=wind_speed_ms&s=KPAE&r=30d&view=wind/);
      await expect(
        page.getByRole("img", { name: /Wind at KPAE: 45 hours, most often from SSW; 10 calm/ }),
      ).toBeVisible();
      await expect(page.locator(".explore-rose .explore-note")).toContainText(
        "Calm (under 1 mph): 10",
      );
      const table = page.locator(".explore-rose .chart-table");
      await table.locator("summary").click();
      await expect(table.getByRole("row").filter({ hasText: "SSW" })).toContainText("SSW0300030");
      expect(await blocking(page)).toEqual([]);
    });
  }
});
