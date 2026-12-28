import { blocking, everything, signedIn } from "./models";
import { expect, test } from "./test";

test.describe("US-0083 the Garden card", () => {
  for (const scheme of ["light", "dark"] as const) {
    test(`shows the season and the soil (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      await signedIn(page, everything(-120));
      await page.goto("/");
      const card = page.locator(".garden-card");
      await expect(card.locator(".garden-gdd")).toHaveText(
        "1,234 GDD since Jan 1, 120 ahead of normal.",
      );
      await expect(card.locator(".garden-chill")).toContainText("412 chill hours since Nov 1");
      await expect(card.locator(".garden-soil")).toHaveText("Soil at 6 cm: 43°F now");
      await expect(card.getByRole("list", { name: /Soil temperature/ }).locator("li")).toHaveCount(
        3,
      );
      await page.getByRole("button", { name: "Profile and settings" }).click();
      await page.getByRole("button", { name: "Metric" }).click();
      await expect(card.locator(".garden-gdd")).toHaveText(
        "686 GDD (°C) since Jan 1, 67 ahead of normal.",
      );
      await expect(card.locator(".garden-soil")).toHaveText("Soil at 6 cm: 6°C now");
      expect(await blocking(page)).toEqual([]);
    });
  }

  test("says so when garden.json is missing", async ({ page }) => {
    const models: Record<string, unknown> = { ...everything(-120) };
    delete models["garden.json"];
    await signedIn(page, models);
    await page.goto("/");
    await expect(page.locator(".garden-card")).toContainText("unavailable right now");
  });
});
