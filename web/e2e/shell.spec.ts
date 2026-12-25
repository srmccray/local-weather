import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test.describe("US-0003 app shell", () => {
  test("shell renders and passes WCAG AA checks", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("Greenbank, WA");
    await expect(page.getByRole("status")).toContainText("Service online");
    await expect(page.getByRole("link", { name: "Owner sign in" })).toHaveAttribute(
      "href",
      "/api/v1/auth/login?return_to=%2F",
    );
    const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa"]).analyze();
    const blocking = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
    expect(blocking).toEqual([]);
  });

  test("night theme also passes contrast checks", async ({ page }) => {
    await page.emulateMedia({ colorScheme: "dark" });
    await page.goto("/");
    await expect(page.getByRole("status")).toContainText("Service online");
    await expect(page.getByRole("link", { name: "Owner sign in" })).toBeVisible();
    const results = await new AxeBuilder({ page }).withTags(["wcag2aa"]).analyze();
    expect(results.violations.filter((v) => v.impact === "serious" || v.impact === "critical")).toEqual([]);
  });
});
