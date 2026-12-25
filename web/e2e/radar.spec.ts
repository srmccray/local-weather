import { expect, test } from "@playwright/test";
import { blocking, everything, signedIn } from "./models";

const TILE = /^https:\/\/tilecache\.rainviewer\.com\/v2\/radar\/\w+\/512\/7\/20\/44\/2\/1_1\.png$/;

test.describe("US-0023 radar", () => {
  test("plays recent frames with their times, credited and without a referrer", async ({
    page,
  }) => {
    const tiles = await signedIn(page, everything(-120));
    await page.goto("/");
    const card = page.locator(".radar-card");
    const slider = card.getByRole("slider", { name: "Radar frame" });
    await expect(card.getByRole("button", { name: "Pause" })).toBeVisible();
    // Playing: the slider moves through the frames.
    await expect(slider).not.toHaveValue("12");
    await card.getByRole("button", { name: "Pause" }).click();
    await slider.fill("0");
    await expect(card.locator(".radar-time")).toContainText("2 h 5 min ago");
    await slider.fill("12");
    await expect(card.locator(".radar-time")).toContainText("5 min ago");
    await expect(card.getByRole("link", { name: "Weather data by RainViewer" })).toHaveAttribute(
      "href",
      "https://www.rainviewer.com/",
    );
    await expect.poll(() => tiles.length).toBeGreaterThanOrEqual(13);
    for (const t of tiles) {
      expect(t.url).toMatch(TILE);
      expect(t.referer).toBeUndefined();
    }
    expect(await blocking(page)).toEqual([]);
  });

  test("shows the latest frame paused under reduced motion", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce", colorScheme: "dark" });
    await signedIn(page, everything(10));
    await page.goto("/");
    const card = page.locator(".radar-card");
    await expect(card.getByRole("button", { name: "Play" })).toHaveAttribute(
      "aria-pressed",
      "false",
    );
    await page.waitForTimeout(1200);
    await expect(card.getByRole("slider", { name: "Radar frame" })).toHaveValue("12");
    expect(await blocking(page)).toEqual([]);
  });

  test("says radar is unavailable when the index fails", async ({ page }) => {
    await signedIn(page, everything(-120), null);
    await page.goto("/");
    await expect(page.locator(".radar-card")).toContainText("Radar unavailable");
    await expect(page.locator(".radar-coast")).toHaveCount(1);
  });
});
