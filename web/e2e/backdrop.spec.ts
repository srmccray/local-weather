import { blocking, everything, signedIn } from "./models";
import { expect, test, type Page } from "./test";

async function load(page: Page) {
  await signedIn(page, everything(-120));
  await page.goto("/");
  await expect(page.locator(".hero-temp")).toBeVisible();
}

async function pick(page: Page, label: string) {
  await page.getByRole("button", { name: "Profile and settings" }).click();
  await page.getByRole("group", { name: "Backdrop" }).getByRole("button", { name: label }).click();
  await page.keyboard.press("Escape");
}

test.describe("US-0091 choose a backdrop", () => {
  test("Minimal on first visit; Live sky survives a reload", async ({ page }) => {
    await load(page);
    await expect(page.locator("html")).toHaveAttribute("data-backdrop", "minimal");
    await expect(page.locator(".ambient-backdrop")).toHaveCount(0);
    await pick(page, "Live sky");
    await expect(page.locator(".ambient-backdrop .aura")).toHaveCount(3);
    await page.reload();
    await expect(page.locator(".hero-temp")).toBeVisible();
    await expect(page.locator(".ambient-backdrop")).toHaveAttribute("data-backdrop", "live-sky");
    await expect(page.locator("html")).toHaveAttribute("data-backdrop", "live-sky");
    // The layer is decorative and behind everything.
    const layer = page.locator(".ambient-backdrop");
    await expect(layer).toHaveAttribute("aria-hidden", "true");
    expect(await layer.evaluate((el) => getComputedStyle(el).zIndex)).toBe("-1");
    await pick(page, "Minimal");
    await expect(page.locator(".ambient-backdrop")).toHaveCount(0);
  });

  for (const scheme of ["light", "dark"] as const) {
    test(`axe passes with Live sky (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      await page.addInitScript(() => localStorage.setItem("lw_backdrop", "live-sky"));
      await load(page);
      await expect(page.locator(".ambient-backdrop .aura")).toHaveCount(3);
      const plate = await page
        .locator(".section-title")
        .first()
        .evaluate((el) => getComputedStyle(el).backgroundColor);
      expect(plate).not.toBe("rgba(0, 0, 0, 0)");
      expect(await blocking(page)).toEqual([]);
    });
  }

  test("nothing animates under reduced motion", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.addInitScript(() => localStorage.setItem("lw_backdrop", "live-sky"));
    await load(page);
    await expect(page.locator(".ambient-backdrop .aura")).toHaveCount(3);
    const running = await page.evaluate(() =>
      document
        .getAnimations()
        .map((a) => (a as CSSAnimation).animationName ?? "")
        .filter((n) => n.startsWith("aura")),
    );
    expect(running).toEqual([]);
  });

  test("the auras drift with transform only, and pause while hidden", async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem("lw_backdrop", "live-sky"));
    await load(page);
    const names = await page.evaluate(() =>
      document
        .getAnimations()
        .map((a) => (a as CSSAnimation).animationName ?? "")
        .filter((n) => n.startsWith("aura")),
    );
    expect(names.sort()).toEqual(["aura-drift-a", "aura-drift-b", "aura-drift-c"]);
    await page.evaluate(() => {
      Object.defineProperty(document, "visibilityState", { value: "hidden", configurable: true });
      document.dispatchEvent(new Event("visibilitychange"));
    });
    await expect(page.locator(".ambient-backdrop")).toHaveAttribute("data-paused", "true");
  });

  for (const scheme of ["light", "dark"] as const) {
    test(`Seasons leans the auras toward the season, with axe (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      await load(page);
      await pick(page, "Live sky");
      const layer = page.locator(".ambient-backdrop");
      const sky = await layer.getAttribute("style");
      await pick(page, "Seasons");
      await expect(layer).toHaveAttribute("data-backdrop", "seasons");
      await expect(layer.locator(".aura")).toHaveCount(3);
      expect(await layer.getAttribute("style")).not.toBe(sky);
      expect(await blocking(page)).toEqual([]);
      await page.reload();
      await expect(page.locator(".ambient-backdrop")).toHaveAttribute("data-backdrop", "seasons");
    });
  }
});
