import { expect, test } from "@playwright/test";
import { alertsJson, blocking, everything, signedIn } from "./models";

test.describe("US-0021 tides", () => {
  test("labels king tides, marks now and shows the surge", async ({ page }) => {
    await signedIn(page, everything(-120));
    await page.goto("/");
    const card = page.locator(".tide-card");
    await expect(card.getByRole("heading", { name: "Tides" })).toBeVisible();
    await expect(card.locator('.tide-list li[data-king="true"]').first()).toContainText(
      "King tide",
    );
    await expect(card.locator(".tide-now")).toContainText("and rising");
    await expect(card.locator(".tide-surge-text")).toContainText(
      "above predicted at Port Townsend",
    );
    await expect(card.locator(".tide-surge")).toHaveCount(1);
  });

  for (const scheme of ["light", "dark"] as const) {
    test(`a coastal flood alert flags the card and passes WCAG AA (${scheme})`, async ({
      page,
    }) => {
      await page.emulateMedia({ colorScheme: scheme });
      const alerts = alertsJson();
      await signedIn(page, { ...everything(scheme === "dark" ? 10 : -120), "alerts.json": alerts });
      await page.goto("/");
      const badge = page.getByRole("button", { name: "Coastal Flood", exact: true });
      await expect(badge).toBeVisible();
      expect(await blocking(page)).toEqual([]);
      await badge.click();
      await expect(page.getByRole("dialog", { name: "Coastal flood alert" })).toContainText(
        "Minor coastal flooding.",
      );
      expect(await blocking(page)).toEqual([]);
    });
  }
});
