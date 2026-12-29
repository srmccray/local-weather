import { expect, test } from "./test";
import { blocking, everything, signedIn } from "./models";

test.describe("US-0069 sun arc and moon", () => {
  test("the sun sits where it is and the moon shows its phase", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    // Civil dusk in 2 h, so sunset is in 84 min.
    await signedIn(page, everything(-120));
    await page.goto("/");
    await page.locator("#sky").scrollIntoViewIfNeeded();
    const arc = page.getByRole("img", { name: /% through the day; sets .*, in 1 h 2\d min$/ });
    await expect(arc).toHaveAttribute("data-phase", "day");
    const f = Number(await arc.getAttribute("data-fraction"));
    // Sunrise 538 min before dusk and sunset 36 min before: (538 - 120) / 502 of the day.
    expect(f).toBeCloseTo(418 / 502, 2);
    await expect(page.getByRole("img", { name: "Waxing Gibbous, 92% lit" })).toBeVisible();
    await expect(page.locator(".sky-moon-times")).toHaveText(
      /^Moon sets \d{1,2}:\d\d [AP]M, rises \d{1,2}:\d\d [AP]M$/,
    );
    expect(await blocking(page)).toEqual([]);
  });

  test("before dawn it counts down to sunrise, in night colours", async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem("lw.theme", "Night"));
    // Civil dusk in 10 h, so sunrise (538 min before it) is 62 min away.
    await signedIn(page, everything(-600));
    await page.goto("/");
    await page.locator("#sky").scrollIntoViewIfNeeded();
    await expect(page.getByRole("img", { name: /^Sun rises in 1 h 2 min, at / })).toHaveAttribute(
      "data-phase",
      "before",
    );
    expect(await blocking(page)).toEqual([]);
  });
});
