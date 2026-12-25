import { expect, test } from "@playwright/test";
import { alertsJson, blocking, everything, marineJson, signedIn } from "./models";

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

test.describe("US-0024 marine", () => {
  for (const scheme of ["light", "dark"] as const) {
    test(`shows both zones, the model waves and an advisory (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      const advisory = {
        id: "urn:oid:sca",
        event: "Small Craft Advisory",
        headline: "Small Craft Advisory until 4 PM PST Saturday",
        area: "Northern Inland Waters",
        zones: ["PZZ133"],
      };
      await signedIn(page, {
        ...everything(scheme === "dark" ? 10 : -120),
        "marine.json": marineJson([advisory]),
      });
      await page.goto("/");
      const card = page.locator(".marine-card");
      await expect(card.locator(".marine-alert")).toContainText("Small Craft Advisory until 4 PM");
      await expect(card.getByRole("article", { name: "Admiralty Inlet" })).toContainText(
        "S 25–35 kt, gusts 45",
      );
      await expect(card.locator(".marine-caveat")).toContainText("not for navigation");
      await card.getByText("Full forecast").first().click();
      await expect(card.getByText("Waves around 2 ft or less.", { exact: false })).toBeVisible();
      expect(await blocking(page)).toEqual([]);
    });
  }
});
