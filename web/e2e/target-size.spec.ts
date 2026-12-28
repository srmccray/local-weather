import { blocking, everything, signedIn } from "./models";
import { expect, test } from "./test";

for (const width of [412, 1280]) {
  test(`US-0096 every control is at least 24 px at ${width} px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await signedIn(page, everything(-120));
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "The last year" })).toBeVisible();
    const small = await page.evaluate(() => {
      const inline = (e: Element) => {
        // A link inside running text is exempt (SC 2.5.8 "inline").
        const p = e.parentElement;
        return (
          e.tagName === "A" && !!p && (p.textContent ?? "").trim() !== (e.textContent ?? "").trim()
        );
      };
      return (
        [...document.querySelectorAll<HTMLElement>("a[href], button, input, select, summary")]
          .filter((e) => e.offsetParent !== null && !e.closest(".visually-hidden, dialog"))
          // The heatmap's cells have a full-size equivalent: the "Open a day" picker.
          .filter((e) => !e.classList.contains("history-cell") && !inline(e))
          .map((e) => ({ e, r: e.getBoundingClientRect() }))
          .filter(({ r }) => r.width < 24 || r.height < 24)
          .map(
            ({ e, r }) =>
              `${e.tagName} "${(e.textContent ?? "").trim().slice(0, 30)}" ${Math.round(r.width)}x${Math.round(r.height)}`,
          )
      );
    });
    expect(small).toEqual([]);
    expect(await blocking(page)).toEqual([]);
  });
}

test("US-0096 the day picker opens the same day as its cell", async ({ page }) => {
  await signedIn(page, everything(-120));
  await page.goto("/");
  const cell = page.locator('.history-cell[data-index="300"]');
  const label = (await cell.getAttribute("aria-label")) ?? "";
  await cell.click();
  const drawer = page.locator(".history-drawer");
  await expect(drawer).toBeVisible();
  const title = await drawer.locator("#history-day-title").textContent();
  await drawer.getByRole("button", { name: "Close" }).click();
  const date = await page.evaluate(() => {
    const d = new Date(Date.now() - 65 * 86_400_000);
    return new Intl.DateTimeFormat("en-CA", { timeZone: "UTC" }).format(d);
  });
  await page.getByLabel("Open a day").fill(date);
  await page.getByRole("button", { name: "Open", exact: true }).click();
  await expect(drawer).toBeVisible();
  expect(label.length).toBeGreaterThan(0);
  expect(await drawer.locator("#history-day-title").textContent()).toBe(title);
});
