import { expect, test, type Page } from "./test";
import { blocking, everything, signedIn } from "./models";

async function load(page: Page) {
  await signedIn(page, everything(-120));
  await page.goto("/");
  await expect(page.locator(".hero-temp")).toBeVisible();
  await expect(page.getByRole("heading", { name: "The last year" })).toBeVisible();
}

test.describe("US-0065 sections and layout", () => {
  test("jump to a section", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await load(page);
    const nav = page.getByRole("navigation", { name: "Sections" });
    await expect(nav.getByRole("link", { name: "Now" })).toHaveAttribute("aria-current", "true");
    await nav.getByRole("link", { name: "Coast" }).click();
    await expect(page.getByRole("heading", { name: "Coast", level: 2 })).toBeFocused();
    await expect(nav.getByRole("link", { name: "Coast" })).toHaveAttribute("aria-current", "true");
    const navBottom = (await nav.boundingBox())!.y + (await nav.boundingBox())!.height;
    const tides = await page.getByRole("heading", { name: "Tides", level: 3 }).boundingBox();
    expect(tides!.y).toBeGreaterThan(navBottom);
    expect(tides!.y).toBeLessThan(navBottom + 120);
    expect(new URL(page.url()).hash).toBe("#coast");
    expect(await blocking(page)).toEqual([]);
  });

  test("the current chip follows the scroll", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await load(page);
    await page.locator("#climate").scrollIntoViewIfNeeded();
    await page.evaluate(() => document.getElementById("climate")!.scrollIntoView());
    await expect(
      page.getByRole("navigation", { name: "Sections" }).getByRole("link", { name: "Climate" }),
    ).toHaveAttribute("aria-current", "true");
  });

  test("the header repeats the temperature once the hero scrolls away", async ({ page }) => {
    await load(page);
    const pill = page.locator(".header-temp");
    await expect(pill).toHaveAttribute("data-shown", "false");
    await page.evaluate(() => document.getElementById("coast")!.scrollIntoView());
    await expect(pill).toHaveAttribute("data-shown", "true");
    await expect(pill).toContainText("47°F");
    const header = await page.locator("header.shell-header").boundingBox();
    expect(header!.height).toBeLessThanOrEqual(64);
  });

  test("desktop uses the width", async ({ page }, info) => {
    test.skip(info.project.name !== "chromium-desktop", "a desktop layout");
    await page.setViewportSize({ width: 412, height: 900 });
    await load(page);
    const phoneHeight = await page.evaluate(() => document.documentElement.scrollHeight);
    await page.setViewportSize({ width: 1440, height: 900 });
    await expect
      .poll(() => page.evaluate(() => document.documentElement.scrollHeight))
      .toBeLessThan(phoneHeight * 0.6);
    const [tides, marine] = [
      await page.locator(".tide-card").boundingBox(),
      await page.locator(".marine-card").boundingBox(),
    ];
    expect(Math.abs(tides!.y - marine!.y)).toBeLessThan(2);
    expect(marine!.x).toBeGreaterThan(tides!.x + 300);
    // Polled: a card that revealed late is still rising 8 px into place.
    await expect
      .poll(async () => {
        const hero = await page.locator("#main .hero").boundingBox();
        const next48 = await page.locator(".next48").boundingBox();
        return Math.abs(hero!.y - next48!.y);
      })
      .toBeLessThan(2);
    expect(await blocking(page)).toEqual([]);
  });
});
