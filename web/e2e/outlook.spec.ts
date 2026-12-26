import { expect, test } from "@playwright/test";
import { blocking, everything, signedIn } from "./models";

type Almanac = { days: { date: string }[] };
type Daily = { days: { day: string }[] };
const tz = "America/Los_Angeles";

test.describe("US-0070 day detail sheet", () => {
  test("open a day, page through the week, and Escape returns focus", async ({ page }) => {
    const models = everything(-120);
    // The tide fixture runs from 4 h ago to 28 h ahead; open the day that holds most of it.
    const local = (ms: number) => new Date(ms).toLocaleDateString("en-CA", { timeZone: tz });
    const target = local(Date.now() + 20 * 3_600_000);
    const daily = models["daily.json"] as Daily;
    const index = daily.days.findIndex((d) => d.day === target);
    test.skip(index < 0, "the daily fixture does not reach that day");
    const almanac = models["almanac.json"] as Almanac;
    almanac.days.push({ ...almanac.days[0], date: target });
    await signedIn(page, models);
    await page.goto("/");

    const row = page.locator(".outlook-row").nth(index);
    await row.click();
    const sheet = page.getByRole("dialog");
    await expect(sheet).toHaveAttribute("data-day", target);
    await expect(sheet.getByRole("heading", { level: 2 })).toContainText(
      new Date(`${target}T12:00:00Z`).toLocaleDateString("en-US", {
        weekday: "long",
        timeZone: "UTC",
      }),
    );
    await expect(sheet.getByRole("slider", { name: /^Hour of / })).toBeVisible();
    await expect(sheet.locator(".day-sheet-facts dd").first()).not.toHaveText("—");
    await expect(sheet.locator(".day-sheet-tides li").first()).toBeVisible();
    expect(await blocking(page)).toEqual([]);

    // A phone gets a bottom sheet, a desktop a side panel.
    const box = (await sheet.boundingBox())!;
    const vp = page.viewportSize()!;
    if (vp.width < 600) expect(box.y + box.height).toBeCloseTo(vp.height, 0);
    else expect(box.x + box.width).toBeCloseTo(vp.width, 0);

    await page.keyboard.press("Escape");
    await expect(sheet).toBeHidden();
    await expect(row).toBeFocused();
  });

  test("swiping moves to the next day", async ({ page }) => {
    await signedIn(page, everything(-120));
    await page.goto("/");
    await page.locator(".outlook-row").first().click();
    const sheet = page.getByRole("dialog");
    const first = await sheet.getAttribute("data-day");
    const head = sheet.locator(".day-sheet-head h2");
    const b = (await head.boundingBox())!;
    const ev = (x: number) => ({
      clientX: x,
      clientY: b.y + 5,
      pointerId: 3,
      pointerType: "touch",
      isPrimary: true,
    });
    await head.dispatchEvent("pointerdown", ev(b.x + b.width * 0.8));
    await head.dispatchEvent("pointerup", ev(b.x + b.width * 0.8 - 120));
    await expect(sheet).not.toHaveAttribute("data-day", first!);
    await page.keyboard.press("Escape");
    await expect(page.locator(".outlook-row").nth(1)).toBeFocused();
  });

  test("night theme passes axe with the sheet open", async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem("lw.theme", "Night"));
    await signedIn(page, everything(-120));
    await page.goto("/");
    await page.locator(".outlook-row").first().click();
    await expect(page.getByRole("dialog")).toBeVisible();
    expect(await blocking(page)).toEqual([]);
  });
});
