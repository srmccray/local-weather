import { expect, test } from "@playwright/test";
import { everything, nowJson, signedIn } from "./models";

const named = (names: string[]) =>
  `document.getAnimations().filter((a) => ${JSON.stringify(names)}.includes(a.animationName)).length`;

test.describe("US-0068 motion", () => {
  test("a refresh animates only what changed", async ({ page }) => {
    const models: Record<string, unknown> = everything(-120);
    await signedIn(page, models);
    await page.goto("/");
    const temp = page.locator(".hero-temp");
    await expect(temp).toHaveText("47°F");
    await page.evaluate(() => {
      const w = window as unknown as { seen: string[] };
      w.seen = [];
      const el = document.querySelector(".hero-temp")!;
      new MutationObserver(() => w.seen.push(el.textContent ?? "")).observe(el, {
        childList: true,
        characterData: true,
        subtree: true,
      });
    });
    const warmer = nowJson(1);
    warmer.stations.K0S9.temperature_c = 9.44;
    models["now.json"] = warmer;
    // The tab returning triggers a refresh (TASK-0017).
    await page.evaluate(() => document.dispatchEvent(new Event("visibilitychange")));
    await expect(temp).toHaveText("49°F");
    await expect(temp).toHaveAttribute("aria-label", "Temperature 49°F");
    const seen = await page.evaluate(() => (window as unknown as { seen: string[] }).seen);
    expect(seen).toContain("48°F");
    expect(seen.at(-1)).toBe("49°F");
    expect(await page.evaluate(named(["reveal", "draw-on"]))).toBe(0);
  });

  test("cards on screen at load stay still; cards below reveal once", async ({ page }) => {
    await signedIn(page, everything(-120));
    await page.goto("/");
    await expect(page.locator(".hero-temp")).toBeVisible();
    await expect(page.locator("#main .hero")).toHaveAttribute("data-reveal", "none");
    const history = page.locator(".history-card");
    await expect(history).toHaveAttribute("data-reveal", "pending");
    await history.scrollIntoViewIfNeeded();
    await expect(history).toHaveAttribute("data-reveal", "in");
  });

  test("reduced motion turns it all off and the theme switch is instant", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await signedIn(page, everything(-120));
    await page.goto("/");
    await expect(page.locator(".hero-temp")).toBeVisible();
    await page.waitForTimeout(1_000);
    expect(await page.evaluate(() => document.getAnimations().length)).toBe(0);
    expect(await page.locator("[data-reveal]").count()).toBe(0);
    await page.getByRole("button", { name: "Profile and settings" }).click();
    await page.getByRole("button", { name: "Night" }).click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "night");
    expect(await page.evaluate(() => document.getAnimations().length)).toBe(0);
  });
});
