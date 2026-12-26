import { expect, test } from "@playwright/test";
import { blocking, everything, signedIn } from "./models";
import { openProfile } from "./menus";

test.describe("US-0062 Tideline identity", () => {
  test("reduced motion is global", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await signedIn(page, everything(-120));
    await page.goto("/");
    await expect(page.locator(".hero-temp")).toBeVisible();
    await page.getByRole("button", { name: "Profile and settings" }).click();
    await page.waitForTimeout(1_000);
    expect(await page.evaluate(() => document.getAnimations().length)).toBe(0);
  });

  test("the tideline is a decorative hairline under the header", async ({ page }) => {
    await signedIn(page, everything(-120));
    await page.goto("/");
    const line = page.locator("header .tideline");
    await expect(line).toBeVisible();
    await expect(line).toHaveAttribute("aria-hidden", "true");
    expect(await line.locator("path").getAttribute("d")).toMatch(/^M0\.0 /);
  });

  for (const scheme of ["light", "dark"] as const) {
    test(`the menu and header pass WCAG AA (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      await signedIn(page, everything(scheme === "dark" ? 10 : -120));
      await page.goto("/");
      await expect(page.locator(".hero-temp")).toBeVisible();
      await openProfile(page);
      expect(await blocking(page)).toEqual([]);
    });
  }
});
