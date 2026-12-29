import { expect, test } from "./test";
import { blocking, everything, signedIn } from "./models";
import { openProfile } from "./menus";

/**
 * TASK-0113, ADR-0034 §2: no menu control wraps, clips or overflows, at 320, 412 and 1280 px,
 * in both themes, at 100 % and 200 % text. Segments may stack into a list by design, but no
 * label may break across lines and nothing may leave the panel.
 */
for (const width of [320, 412, 1280]) {
  for (const duskAgo of [-120, 10]) {
    for (const text of [1, 2]) {
      const theme = duskAgo < 0 ? "day" : "night";
      test(`the menu fits at ${width} px, ${theme}, ${text * 100} % text`, async ({
        page,
      }, info) => {
        test.skip(info.project.name !== "chromium-desktop", "one browser covers the grid");
        await page.setViewportSize({ width, height: 860 });
        await page.emulateMedia({ reducedMotion: "reduce" });
        await signedIn(page, everything(duskAgo));
        await page.goto("/");
        await expect(page.locator(".hero-temp")).toBeVisible();
        if (text === 2)
          await page.evaluate(() => (document.documentElement.style.fontSize = "200%"));
        await openProfile(page);
        const problems = await page.locator(".profile-panel").evaluate((panel) => {
          const out: string[] = [];
          const box = panel.getBoundingClientRect();
          if (box.right > innerWidth + 1)
            out.push(`panel past the screen by ${box.right - innerWidth}`);
          for (const el of panel.querySelectorAll<HTMLElement>("*")) {
            const r = el.getBoundingClientRect();
            if (r.width === 0) continue;
            if (r.left < box.left - 1 || r.right > box.right + 1)
              out.push(`${el.className || el.tagName} leaves the panel`);
          }
          for (const g of panel.querySelectorAll<HTMLElement>("[role=group]")) {
            const name = g.getAttribute("aria-label");
            if (g.scrollWidth > g.clientWidth + 1) out.push(`${name} overflows`);
            for (const b of g.querySelectorAll<HTMLElement>("button")) {
              if (b.scrollWidth > b.clientWidth + 1) out.push(`${b.textContent} is clipped`);
              const label = b.querySelector(".backdrop-name") ?? b;
              const range = document.createRange();
              range.selectNodeContents(label);
              const lines = new Set([...range.getClientRects()].map((x) => Math.round(x.top)));
              if (lines.size > 1) out.push(`"${label.textContent}" wraps`);
            }
          }
          return out;
        });
        expect(problems).toEqual([]);
      });
    }
  }
}

test("each backdrop tile shows a preview of its backdrop", async ({ page }) => {
  await signedIn(page, everything(-120));
  await page.goto("/");
  await openProfile(page);
  const tiles = page.getByRole("group", { name: "Backdrop" }).getByRole("button");
  await expect(tiles).toHaveText(["Live sky", "Seasons", "Tideline", "Minimal"]);
  const previews = await tiles.evaluateAll((buttons) =>
    buttons.map((b) => {
      const thumb = b.querySelector(".backdrop-thumb")!;
      return [thumb.getBoundingClientRect().height > 0, getComputedStyle(thumb).backgroundImage];
    }),
  );
  for (const [shown, image] of previews.slice(0, 3)) {
    expect(shown).toBe(true);
    expect(image).toContain("gradient");
  }
  expect(previews[3]).toEqual([true, "none"]);
  // Distinct previews, not one swatch repeated.
  expect(new Set(previews.map(([, image]) => image)).size).toBe(4);
  await tiles.getByText("Tideline").click();
  await expect(page.locator("html")).toHaveAttribute("data-backdrop", "tideline");
  await expect(tiles.nth(2)).toHaveAttribute("aria-pressed", "true");
  expect(await blocking(page)).toEqual([]);
});
