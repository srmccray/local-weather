import { expect, test } from "./test";
import { alertsJson, blocking, everything, marineJson, signedIn, tidesJson } from "./models";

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

test.describe("US-0097 the king tide in words", () => {
  test("says the next king high within 24 hours, and nothing without one", async ({ page }) => {
    await signedIn(page, everything(-120));
    await page.goto("/");
    const note = page.locator(".tide-card .tide-king-note");
    await expect(note).toHaveText(
      /^King tide (tonight|today|tomorrow) at \d{1,2}:\d{2}\s?(AM|PM), 13\.6 ft$/,
    );
    expect(await blocking(page)).toEqual([]);

    const plain = tidesJson();
    plain.extremes = plain.extremes.map((e) => ({ ...e, king: false }));
    await signedIn(page, { ...everything(-120), "tides.json": plain });
    await page.reload();
    await expect(page.locator(".tide-card .tide-list")).toBeVisible();
    await expect(note).toHaveCount(0);
  });
});
