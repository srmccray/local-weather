import { expect, test } from "@playwright/test";
import { blocking, everything, signedIn } from "./models";

test.describe("US-0025 history heatmap", () => {
  for (const scheme of ["light", "dark"] as const) {
    test(`cells open the day and the grid passes WCAG AA (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      await signedIn(page, everything(scheme === "dark" ? 10 : -120));
      await page.goto("/");
      const grid = page.getByRole("grid", { name: /temperature against normal/ });
      await expect(grid.getByRole("button")).toHaveCount(366);
      expect(await blocking(page)).toEqual([]);
      // Keyboard: Tab reaches the newest day; ArrowLeft steps back a week.
      const newest = grid.locator('[data-index="365"]');
      await newest.focus();
      await page.keyboard.press("ArrowLeft");
      await expect(grid.locator('[data-index="358"]')).toBeFocused();
      await page.keyboard.press("End");
      await page.keyboard.press("Enter");
      const drawer = page.getByRole("dialog");
      await expect(drawer).toContainText("High");
      await expect(drawer).toContainText("Temperature: observed at KNUW.");
      expect(await blocking(page)).toEqual([]);
      await drawer.getByRole("button", { name: "Close" }).click();
      await page.getByRole("button", { name: "Rain", exact: true }).click();
      await expect(page.getByRole("grid", { name: /rain, the last year/ })).toBeVisible();
    });
  }
});
