import { expect, test, type Page } from "./test";
import { everything, signedIn } from "./models";

/** US-0105: stars on a clear night and falling weather while it falls (ADR-0032 §6). */
type Models = ReturnType<typeof everything>;

/** The fixtures with the sky cleared: no cloud, no rain, a clear description. */
function clear(models: Models): Models {
  const now = structuredClone(models["now.json"]);
  now.stations.K0S9.description = "Clear";
  const hourly = structuredClone(models["hourly.json"]);
  hourly.hours = hourly.hours.map((h) => ({ ...h, sky_cover_pct: 10, precip_mm: 0 }));
  return { ...models, "now.json": now, "hourly.json": hourly };
}

async function liveSky(page: Page, models: Models) {
  await page.addInitScript(() => localStorage.setItem("lw_backdrop", "live-sky"));
  await signedIn(page, models);
  await page.goto("/");
  await expect(page.locator(".hero-temp")).toBeVisible();
  return page.locator('.ambient-backdrop[data-backdrop="live-sky"]');
}

const NIGHT = 10; // minutes after dusk
const DAY = -120;

test.describe("US-0105 stars and falling weather in the Live sky", () => {
  test("a clear night shows stars", async ({ page }) => {
    const layer = await liveSky(page, clear(everything(NIGHT)));
    await expect(layer).toHaveAttribute("data-sky", "night");
    await expect(layer.locator(".sky-stars .star")).toHaveCount(40);
    const opacity = await layer.locator(".sky-stars").evaluate((s) => getComputedStyle(s).opacity);
    expect(Number(opacity)).toBeGreaterThan(0.8);
  });

  test("no stars by day", async ({ page }) => {
    const layer = await liveSky(page, clear(everything(DAY)));
    await expect(layer.locator(".aura")).toHaveCount(3);
    await expect(layer.locator(".sky-stars")).toHaveCount(0);
  });

  test("no stars under an overcast night", async ({ page }) => {
    // The default fixtures are overcast and raining.
    const layer = await liveSky(page, everything(NIGHT));
    await expect(layer.locator(".aura")).toHaveCount(3);
    await expect(layer.locator(".sky-stars")).toHaveCount(0);
  });

  test("rain falls while it rains, and not when it is clear", async ({ page }) => {
    const layer = await liveSky(page, everything(DAY));
    await expect(layer.locator('.sky-falling[data-falling="rain"] .drop')).toHaveCount(24);
    const names = await page.evaluate(() =>
      document.getAnimations().map((a) => (a as CSSAnimation).animationName),
    );
    expect(names).toContain("rain-fall");
    const dry = await liveSky(page, clear(everything(DAY)));
    await expect(dry.locator(".aura")).toHaveCount(3);
    await expect(dry.locator(".sky-falling")).toHaveCount(0);
  });

  test("under reduced motion the stars hold still and nothing falls", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    const night = await liveSky(page, clear(everything(NIGHT)));
    await expect(night.locator(".sky-stars .star")).toHaveCount(40);
    expect(await page.evaluate(() => document.getAnimations().length)).toBe(0);
    const rain = await liveSky(page, everything(DAY));
    await expect(rain.locator(".sky-falling")).toBeHidden();
    expect(await page.evaluate(() => document.getAnimations().length)).toBe(0);
  });
});
