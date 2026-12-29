import { expect, test } from "./test";
import { blocking, everything, signedIn } from "./models";
import { openProfile } from "./menus";

/** TASK-0114, ADR-0034 §4: on phones the menu is a bottom sheet over a scrim. */
test.describe("US-0114 the menu as a sheet on phones", () => {
  test.beforeEach(async ({ page }, info) => {
    if (info.project.name === "chromium-desktop")
      await page.setViewportSize({ width: 412, height: 860 });
  });

  for (const duskAgo of [-120, 10]) {
    test(`it opens as a bottom sheet over a scrim (${duskAgo < 0 ? "day" : "night"})`, async ({
      page,
    }) => {
      await signedIn(page, everything(duskAgo));
      await page.goto("/");
      await openProfile(page);
      const sheet = page.locator(".profile-panel");
      const box = (await sheet.boundingBox())!;
      const height = page.viewportSize()!.height;
      expect(Math.round(box.y + box.height)).toBe(height);
      expect(box.width).toBe(page.viewportSize()!.width);
      expect(box.height).toBeLessThanOrEqual(height * 0.85 + 1);
      // A real scrim catches the tap: nothing under it can be activated.
      const hit = await page.evaluate(
        ([x, y]) => document.elementFromPoint(x, y)?.className,
        [box.width / 2, box.y / 2],
      );
      expect(hit).toBe("profile-scrim");
      await expect(page.locator(".profile-scrim")).toHaveCSS(
        "background-color",
        "rgba(0, 0, 0, 0.4)",
      );
      await expect(page.getByRole("button", { name: "Close", exact: true })).toBeVisible();
      expect(await blocking(page)).toEqual([]);
    });
  }

  test("tapping the scrim closes it and returns focus to the avatar", async ({ page }) => {
    await signedIn(page, everything(-120));
    await page.goto("/");
    await openProfile(page);
    const box = (await page.locator(".profile-panel").boundingBox())!;
    const url = page.url();
    await page.mouse.click(box.width / 2, box.y / 2);
    await expect(page.getByRole("dialog", { name: "Profile and settings" })).toBeHidden();
    // The tap did not reach the section links under the scrim.
    expect(page.url()).toBe(url);
    await expect(page.getByRole("button", { name: /^Profile and settings/ })).toBeFocused();
  });

  test("the handle is a Close button", async ({ page }) => {
    await signedIn(page, everything(-120));
    await page.goto("/");
    await openProfile(page);
    await expect(page.getByRole("button", { name: "US", exact: true })).toBeFocused();
    await page.getByRole("button", { name: "Close", exact: true }).click();
    await expect(page.getByRole("dialog", { name: "Profile and settings" })).toBeHidden();
    await expect(page.getByRole("button", { name: /^Profile and settings/ })).toBeFocused();
  });

  test("at 200 % text the sheet scrolls to Sign out", async ({ page }) => {
    await signedIn(page, everything(-120));
    await page.goto("/");
    await expect(page.locator(".hero-temp")).toBeVisible();
    await page.evaluate(() => (document.documentElement.style.fontSize = "200%"));
    await openProfile(page);
    const sheet = page.locator(".profile-panel");
    expect(await sheet.evaluate((el) => el.scrollHeight > el.clientHeight)).toBe(true);
    const signOut = page.getByRole("button", { name: "Sign out", exact: true });
    await signOut.scrollIntoViewIfNeeded();
    await expect(signOut).toBeInViewport();
    // The handle stays at the top of the sheet while it scrolls.
    await expect(page.getByRole("button", { name: "Close", exact: true })).toBeInViewport();
  });
});

test("desktop keeps the anchored panel, with no scrim", async ({ page }, info) => {
  test.skip(info.project.name !== "chromium-desktop", "a desktop layout");
  await signedIn(page, everything(-120));
  await page.goto("/");
  await openProfile(page);
  const box = (await page.locator(".profile-panel").boundingBox())!;
  expect(box.y).toBeLessThan(100);
  expect(box.width).toBeLessThanOrEqual(20 * 16 + 1);
  await expect(page.getByRole("button", { name: "Close", exact: true })).toBeHidden();
  await expect(page.locator(".profile-scrim")).toBeHidden();
});

test("on a short desktop window the panel scrolls inside to Sign out", async ({ page }, info) => {
  test.skip(info.project.name !== "chromium-desktop", "a desktop layout");
  await page.setViewportSize({ width: 1280, height: 600 });
  await signedIn(page, everything(-120));
  await page.goto("/");
  await openProfile(page);
  const panel = page.locator(".profile-panel");
  const box = (await panel.boundingBox())!;
  // The panel ends inside the window, and scrolls rather than running off its bottom.
  expect(box.y + box.height).toBeLessThanOrEqual(600);
  expect(await panel.evaluate((el) => el.scrollHeight > el.clientHeight)).toBe(true);
  const signOut = page.getByRole("button", { name: "Sign out", exact: true });
  await signOut.scrollIntoViewIfNeeded();
  await expect(signOut).toBeInViewport();
  await expect(page.getByRole("link", { name: "Data explorer" })).toBeVisible();
});
