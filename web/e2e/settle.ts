import { expect, type Page } from "@playwright/test";

/**
 * Reveal every card and wait for finite animations to end (TASK-0068), so axe sees final
 * colours and checks cards below the fold too. Scrolls the page in half-screen steps, as a
 * reader would, then returns to where it was. Endless ambient loops (the sun, rain) are ignored.
 */
export async function settled(page: Page) {
  await page.evaluate(async () => {
    const frame = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
    const start = window.scrollY;
    const step = Math.max(200, window.innerHeight / 2);
    for (let y = 0; y < document.documentElement.scrollHeight; y += step) {
      window.scrollTo(0, y);
      await frame();
    }
    window.scrollTo(0, start);
    await frame();
  });
  await expect.poll(() => page.locator('[data-reveal="pending"]').count()).toBe(0);
  await expect
    .poll(() =>
      page.evaluate(
        () =>
          document
            .getAnimations()
            .filter(
              (a) =>
                a.playState === "running" &&
                Number.isFinite(Number(a.effect?.getComputedTiming().endTime ?? Infinity)),
            ).length,
      ),
    )
    .toBe(0);
}
