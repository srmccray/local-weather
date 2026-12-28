import { blocking, everything, signedIn } from "./models";
import { nowcastFixture } from "../src/nowcast/fixture";
import { expect, test } from "./test";

const doc = (minutesOld: number, over = {}) => ({
  schema: 1,
  generated_at: new Date(Date.now() - minutesOld * 60_000).toISOString(),
  ...nowcastFixture(Date.now(), over),
});

test.describe("US-0089 the nowcast strip", () => {
  for (const scheme of ["light", "dark"] as const) {
    test(`shows the next two hours in the hero (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      await signedIn(page, everything(-120));
      await page.goto("/");
      const strip = page.locator(".hero .nowcast");
      await expect(strip.locator(".nowcast-text")).toHaveText(
        /^Light rain starting in about 15 min, easing by \d{1,2}:\d{2} (AM|PM)$/,
      );
      await expect(strip.locator(".nowcast-bars li")).toHaveCount(8);
      const summary = strip.locator(".chart-table summary");
      await summary.click();
      await expect(strip.locator(".chart-table tbody tr")).toHaveCount(8);
      expect(await blocking(page)).toEqual([]);
    });
  }

  test("is hidden when nowcast.json is more than 45 minutes old", async ({ page }) => {
    await signedIn(page, { ...everything(-120), "nowcast.json": doc(46) });
    await page.goto("/");
    await expect(page.locator(".hero-temp")).toBeVisible();
    await expect(page.locator(".nowcast")).toHaveCount(0);
  });

  test("announces a change after a refresh, not the first load", async ({ page }) => {
    const models: Record<string, unknown> = { ...everything(-120), "nowcast.json": doc(1) };
    await signedIn(page, models);
    await page.goto("/");
    const live = page.getByTestId("nowcast-live");
    await expect(page.locator(".nowcast-text")).toContainText("starting in about 15 min");
    await expect(live).toHaveText("");
    models["nowcast.json"] = doc(0, { kind: "dry", start: null, end: null });
    await page.evaluate(() => document.dispatchEvent(new Event("visibilitychange")));
    await expect(page.locator(".nowcast-text")).toHaveText("No rain in the next 2 hours");
    await expect(live).toHaveText("No rain in the next 2 hours");
  });

  test("bars do not animate under reduced motion", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await signedIn(page, everything(-120));
    await page.goto("/");
    const bar = page.locator(".nowcast-bar").nth(2);
    await expect(bar).toBeVisible();
    expect(await bar.evaluate((el) => getComputedStyle(el).transitionDuration)).toBe("0s");
  });
});
