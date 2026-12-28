import { expect, test } from "./test";
import { almanacJson, blocking, everything, hourlyJson, nowJson, signedIn } from "./models";
import { openProfile } from "./menus";

test.describe("US-0017 hero", () => {
  test("shows the latest observation with provenance", async ({ page }) => {
    await signedIn(page, { "now.json": nowJson(12) });
    await page.goto("/");
    await expect(page.getByLabel("Temperature 47°F")).toBeVisible();
    await expect(page.locator(".freshness-line")).toContainText("Port Townsend · 12 min ago");
  });

  test("flags stale data and keeps Metric after a reload", async ({ page }) => {
    await signedIn(page, { "now.json": nowJson(185) });
    await page.goto("/");
    await expect(page.locator(".freshness")).toHaveAttribute("data-state", "stale");
    await openProfile(page);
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
      await signedIn(page, everything(duskAgo));
      await page.goto("/");
      await expect(page.getByLabel("Temperature 47°F")).toBeVisible();
      await expect(page.getByText("Waxing Gibbous")).toBeVisible();
      await expect(page.getByText(/^Rain likely after/)).toBeVisible();
      await expect(page.getByRole("heading", { name: "7-day outlook" })).toBeVisible();
      await page.locator(".outlook-row").first().click();
      expect(await blocking(page)).toEqual([]);
      await page.keyboard.press("Escape");
      expect(await blocking(page)).toEqual([]);
      await page.getByRole("button", { name: /Coastal Flood Advisory/ }).click();
      await expect(page.getByRole("dialog", { name: "Active alerts" })).toBeVisible();
      expect(await blocking(page)).toEqual([]);
    });
  }
});

test.describe("US-0022 sky and theme", () => {
  test("the theme follows the real sunset", async ({ page }) => {
    await signedIn(page, { "now.json": nowJson(5), "almanac.json": almanacJson(10) });
    await page.goto("/");
    await expect(page.locator("html")).toHaveAttribute("data-theme", "night");
    await openProfile(page);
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

test.describe("US-0018 next 48 hours", () => {
  test("scrubs by keyboard and by pointer", async ({ page }) => {
    await signedIn(page, {
      "now.json": nowJson(5),
      "almanac.json": almanacJson(-120),
      "hourly.json": hourlyJson(),
    });
    await page.goto("/");
    const chart = page.getByRole("slider", { name: "Hour of the next 48 hours" });
    await chart.focus();
    await page.keyboard.press("ArrowRight");
    await expect(chart).toHaveAttribute("aria-valuenow", "1");
    await page.keyboard.press("End");
    await expect(chart).toHaveAttribute("aria-valuenow", "47");
    const box = await chart.boundingBox();
    expect(box!.height).toBeGreaterThanOrEqual(44);
    await page.mouse.click(box!.x + 2, box!.y + box!.height / 2);
    await expect(chart).toHaveAttribute("aria-valuenow", "0");
    await expect(page.locator(".next48-readout")).toContainText("rain 10%");
  });
});

test.describe("US-0019 outlook and alerts", () => {
  test("the alert banner leads the page and opens the full text", async ({ page }) => {
    await signedIn(page, everything(-120));
    await page.goto("/");
    const banner = page.getByRole("button", { name: /Coastal Flood Advisory/ });
    // TASK-0098: the event once and the area; the NWS headline is in the dialog.
    await expect(banner).toContainText("Admiralty Inlet");
    await expect(banner).not.toContainText("issued");
    const hero = page.getByRole("heading", { name: "Now" });
    const [b, h] = [await banner.boundingBox(), await hero.boundingBox()];
    expect(b!.y + b!.height).toBeLessThanOrEqual(h!.y);
    await banner.click();
    const dialog = page.getByRole("dialog", { name: "Active alerts" });
    await expect(dialog).toContainText("Avoid driving through flooded roads.");
    await page.keyboard.press("Escape");
    await expect(dialog).toBeHidden();
    await expect(page.locator(".outlook-days")).toHaveAttribute("data-scale", "34-52");
  });
});
