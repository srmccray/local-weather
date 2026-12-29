import { expect, test, type Page } from "./test";
import { blocking, everything, signedIn } from "./models";

type Box = { x: number; y: number; width: number; height: number };
const bottom = (b: Box) => b.y + b.height;
const right = (b: Box) => b.x + b.width;

async function open(page: Page, width: number) {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width, height: 900 });
  await signedIn(page, everything(-120));
  await page.goto("/");
  await page.locator(".tide-list").waitFor();
}

async function box(page: Page, selector: string): Promise<Box> {
  const b = await page.locator(selector).first().boundingBox();
  expect(b, selector).not.toBeNull();
  return b!;
}

test.describe("US-0129 every card wraps cleanly on a phone", () => {
  for (const width of [360, 412, 1280]) {
    test(`no orphaned badge, button or overlapping label at ${width} px`, async ({ page }) => {
      await open(page, width);

      // "King tide" shares a line with its high: it ends above the line's last baseline.
      const king = page.locator(".tide-list li[data-king]").first();
      await king.scrollIntoViewIfNeeded();
      const badge = await box(page, ".tide-list li[data-king] .tide-king");
      const kind = await box(page, ".tide-list li[data-king] .tide-kind");
      expect(Math.abs(badge.y - kind.y)).toBeLessThan(4);
      // The time and height stay together: neither is alone on a line.
      const pieces = page.locator(".tide-list li .tide-when");
      for (const piece of await pieces.all()) {
        const lines = await piece.evaluate((el) => {
          const range = document.createRange();
          range.selectNodeContents(el);
          return new Set([...range.getClientRects()].map((r) => Math.round(r.bottom))).size;
        });
        expect(lines).toBe(1);
      }

      // "Open" shares a row with the date field.
      await page.locator(".history-pick").scrollIntoViewIfNeeded();
      const field = await box(page, "#history-pick-date");
      const button = await box(page, ".history-pick button");
      expect(button.y).toBeLessThan(bottom(field));
      expect(button.x).toBeGreaterThanOrEqual(right(field));

      // The chance labels sit right of the chance line, the temperature labels left of the
      // temperature area: clear of the plot.
      await page.locator(".next48").scrollIntoViewIfNeeded();
      const pop = await box(page, ".next48 .chart-pop");
      const area = await box(page, ".next48 .chart-temp-area");
      for (const text of ["100%", "0%"]) {
        const label = await box(page, `.next48 .chart-label:text-is("${text}")`);
        expect(label.x, text).toBeGreaterThanOrEqual(right(pop) - 1);
      }
      const temps = page.locator(".next48 .chart-label", { hasText: /°$/ });
      for (const label of await temps.all()) {
        const b = (await label.boundingBox())!;
        expect(right(b)).toBeLessThanOrEqual(area.x + 1);
      }
      expect(await blocking(page)).toEqual([]);
    });
  }
});
