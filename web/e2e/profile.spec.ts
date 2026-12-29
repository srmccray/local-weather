import { expect, test } from "./test";
import { blocking, everything, signedIn } from "./models";
import { openProfile, settledMenu } from "./menus";

test.describe("US-0061 profile menu", () => {
  test("preferences live in the profile menu", async ({ page }) => {
    await signedIn(page, everything(-120));
    await page.goto("/");
    await expect(page.getByLabel("Temperature 47°F")).toBeVisible();
    const header = page.locator("header.shell-header");
    await expect(header.getByRole("group")).toHaveCount(0);
    await openProfile(page);
    await page.getByRole("button", { name: "Metric" }).click();
    await page.getByRole("button", { name: "Night" }).click();
    await expect(page.getByLabel("Temperature 8°C")).toBeVisible();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "night");
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog", { name: "Profile and settings" })).toBeHidden();
    await expect(header.getByRole("button")).toHaveCount(1);
  });

  test("the menu is keyboard and screen-reader friendly", async ({ page }) => {
    await signedIn(page, everything(-120));
    await page.goto("/");
    const button = page.getByRole("button", { name: "Profile and settings" });
    await button.focus();
    await page.keyboard.press("Enter");
    const menu = page.getByRole("dialog", { name: "Profile and settings" });
    await settledMenu(page);
    await expect(page.getByRole("button", { name: "US", exact: true })).toBeFocused();
    // The backdrop picker (TASK-0091) follows the theme.
    const names = [
      "Metric",
      "System",
      "Day",
      "Night",
      // The Forecast setting (TASK-0120).
      "Best",
      "NWS",
      "Live sky",
      "Seasons",
      "Tideline",
      "Minimal",
    ];
    for (const name of names) {
      await page.keyboard.press("Tab");
      await expect(page.getByRole("button", { name, exact: true })).toBeFocused();
    }
    // The Data explorer link (TASK-0076) sits just before Sign out.
    await page.keyboard.press("Tab");
    await expect(page.getByRole("link", { name: "Data explorer" })).toBeFocused();
    await page.keyboard.press("Tab");
    await expect(page.getByRole("button", { name: "Sign out", exact: true })).toBeFocused();
    expect(await blocking(page)).toEqual([]);
    await page.keyboard.press("Escape");
    await expect(menu).toBeHidden();
    await expect(button).toBeFocused();
  });

  for (const duskAgo of [-120, 10]) {
    test(`the grouped menu passes axe (${duskAgo < 0 ? "day" : "night"}, TASK-0112)`, async ({
      page,
    }) => {
      await signedIn(page, everything(duskAgo));
      await page.goto("/");
      await openProfile(page);
      const menu = page.getByRole("dialog", { name: "Profile and settings" });
      await expect(menu.getByText("Signed in as")).toBeVisible();
      await expect(menu.getByRole("region", { name: "Display" })).toBeVisible();
      await expect(menu.getByRole("navigation", { name: "Go to" })).toBeVisible();
      expect(await blocking(page)).toEqual([]);
    });
  }

  test("an outside click closes it", async ({ page }) => {
    await signedIn(page, everything(-120));
    await page.goto("/");
    await openProfile(page);
    // Outside the panel: below the desktop panel, or above the phone sheet (TASK-0114).
    const panel = await page.locator(".profile-panel").boundingBox();
    if (!panel) throw new Error("the profile panel is not laid out");
    const sheet = panel.y + panel.height >= page.viewportSize()!.height - 1;
    await page.mouse.click(5, sheet ? panel.y - 16 : panel.y + panel.height + 16);
    await expect(page.getByRole("dialog", { name: "Profile and settings" })).toBeHidden();
  });

  for (const duskAgo of [-120, 10]) {
    test(`the header is compact (${duskAgo < 0 ? "day" : "night"})`, async ({ page }, info) => {
      test.skip(info.project.name !== "chromium-mobile", "412×915 is the phone project");
      await signedIn(page, everything(duskAgo));
      await page.goto("/");
      await expect(page.getByLabel("Temperature 47°F")).toBeVisible();
      const box = await page.locator("header.shell-header").boundingBox();
      expect(page.viewportSize()).toEqual({ width: 412, height: 839 });
      expect(box!.height).toBeLessThanOrEqual(64);
      await expect(page.getByLabel("Temperature 47°F")).toBeInViewport();
    });
  }
});
