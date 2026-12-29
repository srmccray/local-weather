import { expect, test, type Page } from "./test";
import { blocking, everything, signedIn } from "./models";

async function boxes(page: Page) {
  return page.evaluate(() => {
    const box = (sel: string) => {
      const r = document.querySelector(sel)!.getBoundingClientRect();
      return { left: r.left, right: r.right, top: r.top, bottom: r.bottom };
    };
    return {
      temp: box(".hero-temp"),
      condition: box(".hero-condition"),
      wind: box(".wind-compass"),
    };
  });
}

async function open(page: Page, width: number, theme = "Day") {
  await page.addInitScript((t) => localStorage.setItem("lw.theme", t), theme);
  await page.setViewportSize({ width, height: 915 });
  await signedIn(page, everything(-120));
  await page.goto("/");
  await page.locator(".hero-main").waitFor();
}

test.describe("US-0127 the wind beside the conditions on phones", () => {
  for (const width of [360, 412]) {
    for (const theme of ["Day", "Night"]) {
      test(`the compass shares the temperature's row at ${width} px (${theme})`, async ({
        page,
      }) => {
        await open(page, width, theme);
        const { temp, condition, wind } = await boxes(page);
        // Beside the temperature, in the condition column, not on a row of its own.
        expect(wind.left).toBeGreaterThanOrEqual(temp.right);
        expect(Math.abs(wind.left - condition.left)).toBeLessThan(2);
        expect(wind.top).toBeLessThan(temp.bottom);
        await expect(
          page.getByRole("img", { name: /^Wind from the S at 9 mph, gusting/ }),
        ).toBeVisible();
        expect(await blocking(page)).toEqual([]);
      });
    }
  }

  test("the desktop hero keeps the compass below the temperature", async ({ page }) => {
    await open(page, 1280);
    const { temp, wind } = await boxes(page);
    expect(wind.top).toBeGreaterThanOrEqual(temp.bottom);
  });
});
