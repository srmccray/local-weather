import { expect, test } from "@playwright/test";
import { blocking, climateJson, everything, signedIn } from "./models";

test.describe("US-0026 normals and records", () => {
  for (const scheme of ["light", "dark"] as const) {
    test(`the hero chip and climate card pass WCAG AA (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      await signedIn(page, {
        ...everything(scheme === "dark" ? 10 : -120),
        "climate.json": climateJson(57, "high"),
      });
      await page.goto("/");
      await expect(page.locator(".hero .normal-chip").first()).toHaveText("High +11°F vs normal");
      const card = page.locator(".climate-card");
      await expect(card.getByRole("status")).toHaveText("New record high (old: 55°F, 1934)");
      await expect(card).toContainText("Coupeville, 1895–2020");
      await expect(card.getByRole("img", { name: /daily highs and lows/ })).toBeVisible();
      await expect(page.locator(".water-year-card .water-year-total")).toHaveText(
        "14.2 in since Oct 1 · 120% of normal",
      );
      expect(await blocking(page)).toEqual([]);
    });
  }
});
