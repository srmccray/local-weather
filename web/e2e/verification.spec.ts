import { expect, test } from "./test";
import { blocking, everything, signedIn } from "./models";
import { pendingVerification } from "../src/verification/fixture";

test.describe("US-0059 who forecasts my house best", () => {
  for (const scheme of ["light", "dark"] as const) {
    test(`the card names the best source and passes WCAG AA (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      await signedIn(page, everything(scheme === "dark" ? 10 : -120));
      await page.goto("/");
      const card = page.locator(".verification-card");
      await expect(card.locator(".verification-headline")).toHaveText(
        "Best at 24 h: ECMWF, off by 1.1°F on average (runs 0.4°F warm)",
      );
      await expect(card.getByRole("table")).toBeVisible();
      await expect(card.getByRole("rowheader")).toHaveText(["ECMWF", "NWS", "GFS/HRRR"]);
      await expect(
        card.getByRole("img", { name: "NWS: 18% better than the usual chance" }),
      ).toBeVisible();
      expect(await blocking(page)).toEqual([]);
    });
  }

  test("only pending rows from 12 days say scoring needs more data", async ({ page }) => {
    await signedIn(page, { ...everything(-120), "verification.json": pendingVerification() });
    await page.goto("/");
    await expect(page.locator(".verification-card .verification-headline")).toHaveText(
      "Scoring needs more data: 12 of about 90 days so far",
    );
  });
});
