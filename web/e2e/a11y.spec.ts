import { expect, test, type Page } from "./test";
import { blocking, everything, signedIn } from "./models";

/** Cards that scroll sideways by design: the radar map and the last-year calendar. */
const SCROLLS_BY_DESIGN = [".radar-card", ".history-card"];

async function load(page: Page) {
  await signedIn(page, everything(-120));
  await page.goto("/");
  await expect(page.locator(".hero-temp")).toBeVisible();
  await expect(page.getByRole("heading", { name: "The last year" })).toBeVisible();
}

test.describe("US-0072 accessibility pass", () => {
  test("forced colours keep charts readable", async ({ page }) => {
    await page.emulateMedia({ forcedColors: "active" });
    await load(page);
    // The charts render after their read models: wait for each element read below.
    for (const sel of [".chart-temp", ".tide-line", ".chart-axis", ".chart-night", ".history-cell"])
      await page.locator(sel).first().waitFor({ state: "attached" });
    const colours = await page.evaluate(() => {
      const text = getComputedStyle(document.body).color;
      const stroke = (sel: string) => getComputedStyle(document.querySelector(sel)!).stroke;
      const fill = (sel: string) => getComputedStyle(document.querySelector(sel)!).fill;
      return {
        text,
        temp: stroke(".chart-temp"),
        tide: stroke(".tide-line"),
        // Chart labels are HTML over the SVG (TASK-0095).
        axis: getComputedStyle(document.querySelector(".chart-axis")!).color,
        night: fill(".chart-night"),
        // Heatmap bins keep their meaning as patterns rather than colour.
        warm: getComputedStyle(document.querySelector('.history-cell[data-bin="3"]')!)
          .backgroundColor,
        mild: getComputedStyle(document.querySelector('.history-cell[data-bin="1"]')!)
          .backgroundImage,
      };
    });
    expect(colours.temp).toBe(colours.text);
    expect(colours.tide).toBe(colours.text);
    expect(colours.axis).toBe(colours.text);
    expect(colours.night).toBe("rgba(0, 0, 0, 0)");
    expect(colours.warm).toBe(colours.text);
    expect(colours.mild).toContain("repeating-linear-gradient");
    expect(await blocking(page)).toEqual([]);
  });

  test("reflow at 320 px and 200% text", async ({ page }) => {
    // A 640 px window at 200% zoom lays out at 320 CSS px, as WCAG 1.4.10 asks.
    await page.setViewportSize({ width: 640, height: 1280 });
    await load(page);
    await page.evaluate(() => (document.documentElement.style.zoom = "2"));
    await page.waitForTimeout(300);
    const overflow = await page.evaluate((exempt) => {
      const cards = [...document.querySelectorAll<HTMLElement>("#main .card, #main .hero")];
      return cards
        .filter((c) => !exempt.some((s) => c.matches(s)))
        .filter((c) => c.scrollWidth > c.clientWidth + 1)
        .map((c) => `${c.className} ${c.scrollWidth}>${c.clientWidth}`);
    }, SCROLLS_BY_DESIGN);
    expect(overflow).toEqual([]);
    const page_ = await page.evaluate(() => [
      document.documentElement.scrollWidth,
      document.documentElement.clientWidth,
    ]);
    expect(page_[0]).toBeLessThanOrEqual(page_[1] + 1);
  });

  test("every chart has a table", async ({ page }) => {
    await load(page);
    for (const card of [
      ".next48",
      ".tide-card",
      ".climate-card",
      ".water-year-card",
      ".garden-card",
    ]) {
      const summary = page.locator(`${card} .chart-table summary`);
      await summary.scrollIntoViewIfNeeded();
      await summary.click();
      await expect(page.locator(`${card} .chart-table tbody tr`).first()).toBeVisible();
    }
    expect(await blocking(page)).toEqual([]);
  });
});
