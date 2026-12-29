import { expect, test } from "./test";
import { blocking, signedIn } from "./models";
import { openProfile } from "./menus";
import { blended } from "./selection-fixtures";

test.describe("US-0120 know where the forecast comes from", () => {
  for (const scheme of ["light", "dark"] as const) {
    test(`the 48 hours and the scores say which source is in use (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      await signedIn(page, blended(scheme === "dark" ? 10 : -120));
      await page.goto("/");
      await expect(page.locator(".next48-source")).toHaveText([
        "Temperature from ECMWF, best over the last 90 days, adjusted −0.9°F",
      ]);
      const card = page.locator(".verification-card");
      await expect(card.getByRole("list", { name: "Forecast in use" })).toHaveText(
        [
          "Temperature from ECMWF, best over the last 90 days, adjusted −0.9°F",
          "Rain chance from NWS: 3 of 14 days scored",
        ].join(""),
      );
      await expect(card.getByRole("rowheader", { name: /ECMWF/ })).toContainText("In use");
      await expect(card.getByRole("rowheader", { name: /^NWS/ })).not.toContainText("In use");
      expect(await blocking(page)).toEqual([]);
    });
  }

  test("choosing NWS in the profile menu draws NWS's own numbers, and is remembered", async ({
    page,
  }) => {
    await signedIn(page, blended(-120));
    await page.goto("/");
    const readout = page.locator(".next48-readout");
    const high = page.locator(".outlook-high").first();
    await expect(readout).toContainText("41 °F");
    await expect(high).toHaveText("44°");

    await openProfile(page);
    const forecast = page.getByRole("group", { name: "Forecast" });
    await forecast.getByRole("button", { name: "NWS" }).click();
    await expect(forecast.getByRole("button", { name: "NWS" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    await page.keyboard.press("Escape");

    await expect(readout).toContainText("46 °F");
    await expect(high).toHaveText("49°");
    await expect(page.locator(".next48-source")).toHaveText([
      "Temperature from NWS, as chosen in the profile menu",
    ]);
    await expect(
      page.locator(".verification-card").getByRole("rowheader", { name: /^NWS/ }),
    ).toContainText("In use");

    await page.reload();
    await expect(readout).toContainText("46 °F");
  });
});
