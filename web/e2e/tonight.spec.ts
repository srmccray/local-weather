import { expect, test } from "./test";
import { blocking, signedIn } from "./models";
import { withTonight } from "./tonight-fixtures";

const CLOCK = /\d{1,2}:\d\d [AP]M/.source;

test.describe("US-0125 tonight's sky in the Sky card", () => {
  for (const theme of ["Day", "Night"]) {
    test(`aurora and stargazing lines show (${theme})`, async ({ page }) => {
      await page.addInitScript((t) => localStorage.setItem("lw.theme", t), theme);
      await signedIn(page, withTonight(true));
      await page.goto("/");
      const list = page.getByRole("list", { name: "Tonight's sky" });
      await list.scrollIntoViewIfNeeded();
      await expect(list.getByRole("listitem")).toHaveText([
        new RegExp(`^Aurora possible tonight: Kp 6\\+ forecast from ${CLOCK}\\. Look north\\.$`),
        new RegExp(`^Clear and dark ${CLOCK}–${CLOCK}; moon sets ${CLOCK}\\.$`),
      ]);
      await expect(page.locator("html")).toHaveAttribute(
        "data-theme",
        theme === "Night" ? "night" : "day",
      );
      expect(await blocking(page)).toEqual([]);
    });
  }

  test("a quiet night shows neither line", async ({ page }) => {
    await signedIn(page, withTonight(false));
    await page.goto("/");
    await page.locator("#sky").scrollIntoViewIfNeeded();
    await expect(page.getByRole("heading", { name: "Sun and moon" })).toBeVisible();
    await expect(page.getByRole("list", { name: "Tonight's sky" })).toHaveCount(0);
    await expect(page.getByText(/Aurora/)).toHaveCount(0);
  });
});
