import { expect, test, type Page } from "./test";
import { everything, signedIn } from "./models";

/**
 * US-0101: every backdrop can be seen (ADR-0032 §7). Each backdrop's screenshot is compared
 * with Minimal's at the same size and data, and enough of the screen must differ by more
 * than one just-noticeable difference (0.02 in OKLab).
 */
const MIN_SHARE = 0.1;
const JND = 0.02;

/** Tideline's waves sit behind the cards: it joins once the cards are translucent (TASK-0102). */
const BACKDROPS = ["live-sky", "seasons"];
const SIZES = { phone: { width: 412, height: 915 }, desktop: { width: 1280, height: 800 } };
// The theme follows the sun: day is light, night is dark.
const FIXTURES = { "overcast day (light)": -120, "night (dark)": 10 };

async function shot(page: Page, backdrop: string): Promise<string> {
  await page.evaluate((b) => localStorage.setItem("lw_backdrop", b), backdrop);
  await page.reload();
  await expect(page.locator(".hero-temp")).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("data-backdrop", backdrop);
  await page.waitForTimeout(400);
  return (await page.screenshot()).toString("base64");
}

/** The share of pixels (every 3rd on each axis) whose OKLab difference exceeds `jnd`. */
async function visibleShare(page: Page, a: string, b: string, jnd: number): Promise<number> {
  // A blank page has no CSP, so the screenshots can be decoded there.
  const blank = await page.context().newPage();
  try {
    return await blank.evaluate(
      async ([a, b, jnd]) => {
        const pixels = async (s: string) => {
          const bytes = Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
          const img = await createImageBitmap(new Blob([bytes], { type: "image/png" }));
          const canvas = new OffscreenCanvas(img.width, img.height);
          const ctx = canvas.getContext("2d")!;
          ctx.drawImage(img, 0, 0);
          return ctx.getImageData(0, 0, img.width, img.height);
        };
        const lin = (c: number) => {
          const v = c / 255;
          return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
        };
        const lab = (d: Uint8ClampedArray, i: number) => {
          const [r, g, bl] = [lin(d[i]), lin(d[i + 1]), lin(d[i + 2])];
          const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * bl);
          const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * bl);
          const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * bl);
          return [
            0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s,
          ];
        };
        const [p, q] = [await pixels(a as string), await pixels(b as string)];
        let seen = 0;
        let n = 0;
        for (let y = 0; y < p.height; y += 3)
          for (let x = 0; x < p.width; x += 3) {
            const i = (y * p.width + x) * 4;
            const [u, v] = [lab(p.data, i), lab(q.data, i)];
            if (Math.hypot(u[0] - v[0], u[1] - v[1], u[2] - v[2]) > (jnd as number)) seen++;
            n++;
          }
        return seen / n;
      },
      [a, b, jnd] as const,
    );
  } finally {
    await blank.close();
  }
}

test.describe("US-0101 every backdrop can be seen", () => {
  test.beforeEach(({ page: _ }, info) => {
    test.skip(info.project.name !== "chromium-desktop", "sizes are set per test");
  });

  for (const [size, viewport] of Object.entries(SIZES))
    for (const [label, dusk] of Object.entries(FIXTURES))
      test(`each backdrop differs visibly from Minimal: ${size}, ${label}`, async ({ page }) => {
        await page.setViewportSize(viewport);
        // Still frames, so two screenshots compare.
        await page.emulateMedia({ reducedMotion: "reduce" });
        await signedIn(page, everything(dusk));
        await page.goto("/");
        await expect(page.locator(".hero-temp")).toBeVisible();
        const minimal = await shot(page, "minimal");
        for (const backdrop of BACKDROPS) {
          const share = await visibleShare(page, await shot(page, backdrop), minimal, JND);
          console.log(`visible: ${backdrop} ${size} ${label} ${(share * 100).toFixed(1)} %`);
          expect(share, `${backdrop} changes too little of the screen`).toBeGreaterThanOrEqual(
            MIN_SHARE,
          );
        }
      });
});
