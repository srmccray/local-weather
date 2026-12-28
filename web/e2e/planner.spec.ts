import { blocking, dailyJson, everything, signedIn } from "./models";
import { expect, test } from "./test";

test.describe("US-0085 good day for… in the outlook", () => {
  for (const scheme of ["light", "dark"] as const) {
    test(`lists the next window per activity and opens its day (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      await signedIn(page, everything(-120));
      await page.goto("/");
      const section = page.locator(".good-day");
      await expect(section.getByRole("heading", { name: "Good day for…" })).toBeVisible();
      const paint = section.locator('[data-activity="paint"]');
      await expect(paint).toHaveText(/^Painting: (today|tomorrow|[A-Z][a-z]{2}) 11 AM–4 PM$/);
      await expect(section.locator('[data-activity="mow"]')).toHaveText(/1–3 PM$/);
      await expect(section.locator('[data-activity="kayak"]')).toHaveText(
        "No kayaking window fits this week: a small craft advisory is up.",
      );
      expect(await blocking(page)).toEqual([]);

      const button = paint.getByRole("button");
      await button.click();
      const second = dailyJson().days[1].day;
      const title = new Intl.DateTimeFormat("en-US", {
        weekday: "long",
        month: "short",
        day: "numeric",
        timeZone: "UTC",
      }).format(new Date(`${second}T12:00:00Z`));
      const dialog = page.getByRole("dialog");
      await expect(dialog).toBeVisible();
      await expect(dialog).toContainText(title);
      expect(await blocking(page)).toEqual([]);
      await page.keyboard.press("Escape");
      await expect(dialog).toBeHidden();
      await expect(button).toBeFocused();
    });
  }

  test("is absent without planner.json", async ({ page }) => {
    const models: Record<string, unknown> = { ...everything(-120) };
    delete models["planner.json"];
    await signedIn(page, models);
    await page.goto("/");
    await expect(page.locator(".outlook-row").first()).toBeVisible();
    await expect(page.locator(".good-day")).toHaveCount(0);
  });
});
