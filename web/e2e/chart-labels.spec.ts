import { blocking, everything, signedIn } from "./models";
import { expect, test } from "./test";

for (const width of [412, 1280]) {
  test(`US-0095 chart labels stay readable at ${width} px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await signedIn(page, everything(-120));
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "The last year" })).toBeVisible();
    for (const chart of [".tide-chart", ".next48-chart svg", ".climate-chart"]) {
      await page.locator(chart).first().scrollIntoViewIfNeeded();
    }
    const sizes = await page.evaluate(() => {
      const frames = [...document.querySelectorAll(".chart-frame")];
      const labels = frames.flatMap((f) => [...f.querySelectorAll<HTMLElement>(".chart-label")]);
      const svgText = frames.flatMap((f) => [...f.querySelectorAll("svg text")]);
      return {
        frames: frames.length,
        labels: labels.length,
        smallest: Math.min(...labels.map((l) => l.getBoundingClientRect().height)),
        svgText: svgText.length,
        // Every label sits inside its chart horizontally.
        outside: labels.filter((l) => {
          const r = l.getBoundingClientRect();
          const f = l.closest(".chart-frame")!.getBoundingClientRect();
          return r.left < f.left - 1 || r.right > f.right + 1;
        }).length,
      };
    });
    // Tide, 48 hours, the month and the water year.
    expect(sizes.frames).toBe(4);
    expect(sizes.labels).toBeGreaterThan(10);
    expect(sizes.smallest).toBeGreaterThanOrEqual(11);
    expect(sizes.svgText).toBe(0);
    expect(sizes.outside).toBe(0);
    await expect(page.locator(".chart-labels .tide-king").first()).toBeVisible();
    expect(await blocking(page)).toEqual([]);
  });
}
