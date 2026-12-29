import { expect, test, type Page } from "./test";
import { everything, signedIn } from "./models";

/**
 * US-0101: every backdrop can be seen (ADR-0032 §7). Each backdrop's screenshot is compared
 * with Minimal's at the same size and data, and enough of the screen must differ by more
 * than one just-noticeable difference (0.02 in OKLab).
 */
const MIN_SHARE = 0.1;
const JND = 0.02;

const BACKDROPS = ["live-sky", "seasons", "tideline"];
/**
 * On a phone the hero, which keeps its own sky, fills most of the first screen, so the
 * phone is measured one screen down, where translucent cards cross the backdrop.
 */
const SIZES = {
  phone: { viewport: { width: 412, height: 915 }, scrollY: 915 },
  desktop: { viewport: { width: 1280, height: 800 }, scrollY: 0 },
};
const FIXTURES = {
  "overcast day (light)": { dusk: -120, colorScheme: "light" },
  "night (dark)": { dusk: 10, colorScheme: "dark" },
} as const;

async function shot(page: Page, backdrop: string, scrollY: number): Promise<string> {
  await page.evaluate((b) => localStorage.setItem("lw_backdrop", b), backdrop);
  await page.reload();
  await expect(page.locator(".hero-temp")).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("data-backdrop", backdrop);
  // The last card, so the page has its full height before scrolling.
  await expect(page.getByRole("heading", { name: "The last year" })).toBeVisible();
  await page.waitForLoadState("networkidle");
  await page.evaluate((y) => window.scrollTo({ top: y, behavior: "instant" }), scrollY);
  await expect.poll(() => page.evaluate(() => Math.round(window.scrollY))).toBe(scrollY);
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
  // Each test sets its own size, so the phone project would only repeat them.
  test.skip(({ isMobile }) => isMobile, "sizes are set per test");

  for (const [size, { viewport, scrollY }] of Object.entries(SIZES))
    for (const [label, { dusk, colorScheme }] of Object.entries(FIXTURES))
      test(`each backdrop differs visibly from Minimal: ${size}, ${label}`, async ({ page }) => {
        await page.setViewportSize(viewport);
        // Still frames, so two screenshots compare.
        await page.emulateMedia({ reducedMotion: "reduce", colorScheme });
        await signedIn(page, everything(dusk));
        await page.goto("/");
        await expect(page.locator(".hero-temp")).toBeVisible();
        const minimal = await shot(page, "minimal", scrollY);
        for (const backdrop of BACKDROPS) {
          const share = await visibleShare(page, await shot(page, backdrop, scrollY), minimal, JND);
          console.log(`visible: ${backdrop} ${size} ${label} ${(share * 100).toFixed(1)} %`);
          expect(share, `${backdrop} changes too little of the screen`).toBeGreaterThanOrEqual(
            MIN_SHARE,
          );
        }
      });
});

/** The 7-day outlook card's background alpha and blur, with the backdrop and media given. */
async function outlook(
  page: Page,
  backdrop: string,
  media: { name: string; value: string }[] = [],
) {
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("Emulation.setEmulatedMedia", { features: media });
  await page.addInitScript((b) => localStorage.setItem("lw_backdrop", b), backdrop);
  await signedIn(page, everything(-120));
  await page.goto("/");
  const card = page.locator(".card", { has: page.getByRole("heading", { name: "7-day outlook" }) });
  await expect(card).toBeVisible();
  return card.evaluate((el) => {
    const cs = getComputedStyle(el);
    return { background: cs.backgroundColor, blur: cs.backdropFilter };
  });
}

const translucent = (c: string) => /\/\s*0?\.\d+\)$|rgba\([^)]*,\s*0?\.\d+\)$/.test(c);

test.describe("US-0102 the backdrop shows through the cards", () => {
  test("cards are translucent and blurred with a backdrop, and opaque with Minimal", async ({
    page,
  }) => {
    const tide = await outlook(page, "tideline");
    expect(translucent(tide.background), tide.background).toBe(true);
    expect(tide.blur).toBe("blur(12px)");
  });

  test("Minimal keeps the cards opaque", async ({ page }) => {
    const plain = await outlook(page, "minimal");
    expect(translucent(plain.background), plain.background).toBe(false);
    expect(plain.blur).toBe("none");
  });

  for (const media of [
    { name: "prefers-reduced-transparency", value: "reduce" },
    { name: "forced-colors", value: "active" },
  ])
    test(`cards stay opaque under ${media.name}: ${media.value}`, async ({ page }) => {
      const card = await outlook(page, "tideline", [media]);
      expect(card.blur).toBe("none");
      if (media.name !== "forced-colors")
        expect(translucent(card.background), card.background).toBe(false);
    });
});
