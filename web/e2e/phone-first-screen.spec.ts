import { expect, test, type Page } from "./test";
import { blocking, everything, signedIn } from "./models";

async function open(page: Page, width: number, height = 915, theme = "Day") {
  await page.addInitScript((t) => localStorage.setItem("lw.theme", t), theme);
  await page.setViewportSize({ width, height });
  await signedIn(page, everything(-120));
  await page.goto("/");
  await page.locator(".hero-facts").waitFor();
  await page.locator(".next48-caption").waitFor();
}

/** Every hero value that wraps onto more than one line: none may. */
async function split(page: Page) {
  return page.evaluate(() => {
    const sel =
      ".hero-facts dt, .hero-facts dd > :not(.normal-chip), .normal-chip, .freshness-age, .wind-speed, .wind-gust";
    const lines = (el: Element) => {
      const range = document.createRange();
      range.selectNodeContents(el);
      // Visually hidden text (1 px clipped boxes) is not a line.
      const rects = [...range.getClientRects()].filter((r) => r.width > 1 && r.height > 1);
      return new Set(rects.map((r) => Math.round(r.bottom))).size;
    };
    const plain = [...document.querySelectorAll(".hero-facts dd")].filter(
      (dd) => dd.children.length === 0,
    );
    return [...document.querySelectorAll(sel), ...plain]
      .filter((el) => lines(el) > 1)
      .map((el) => `${el.className || el.tagName}: ${el.textContent}`);
  });
}

/** What the hero shows: fact labels and values, the compass, the chip and the age. */
async function inventory(page: Page) {
  return page.evaluate(() => {
    const text = (el: Element | null) => (el?.textContent ?? "").replace(/\s+/g, " ").trim();
    const facts = [...document.querySelectorAll(".hero-facts > div")].map(
      (d) => `${text(d.querySelector("dt"))}=${text(d.querySelector("dd"))}`,
    );
    return {
      facts,
      temp: text(document.querySelector(".hero-temp")),
      condition: text(document.querySelector(".hero-condition")),
      wind: document.querySelector(".wind-compass")?.getAttribute("aria-label"),
      windText: text(document.querySelector(".wind-compass figcaption")),
      freshness: text(document.querySelector(".freshness-line")),
    };
  });
}

test.describe("US-0128 the next 48 hours on the first phone screen", () => {
  test("at 412 × 915 with an alert, the 48-hour headline is on the first screen", async ({
    page,
  }) => {
    await open(page, 412);
    await expect(page.locator(".alert-banner")).toHaveCount(1);
    const box = await page.locator(".next48-caption").boundingBox();
    expect(box).not.toBeNull();
    expect(box!.y + box!.height).toBeLessThanOrEqual(915);
  });

  for (const width of [360, 412]) {
    for (const theme of ["Day", "Night"]) {
      test(`no hero value splits at ${width} px (${theme})`, async ({ page }) => {
        await open(page, width, 800, theme);
        expect(await split(page)).toEqual([]);
        expect(await blocking(page)).toEqual([]);
      });
    }
  }

  test("the phone hero shows everything the desktop hero does", async ({ page }) => {
    await open(page, 1280);
    const desktop = await inventory(page);
    expect(desktop.facts).toHaveLength(5);
    for (const width of [360, 412]) {
      await page.setViewportSize({ width, height: 915 });
      await page.waitForTimeout(100);
      expect(await inventory(page)).toEqual(desktop);
    }
  });
});
