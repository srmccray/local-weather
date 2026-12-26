import { expect, test } from "@playwright/test";
import { blocking, everything, signedIn } from "./models";

type Almanac = { days: { sun: { civil_dusk: string } }[] };

test.describe("US-0066 meteogram", () => {
  test("scrub the forecast by keyboard", async ({ page }) => {
    await signedIn(page, everything(-120));
    await page.goto("/");
    const chart = page.getByRole("slider", { name: "Hour of the next 48 hours" });
    await chart.focus();
    const first = await chart.getAttribute("aria-valuetext");
    for (let i = 0; i < 6; i++) await chart.press("ArrowRight");
    await expect(chart).toHaveAttribute("aria-valuenow", "6");
    // Six hours ahead of the first hour, in the readout and the slider's value.
    const hour = (s: string | null) => s!.split(":")[0] + ":" + s!.split(":")[1].slice(0, 2);
    const ahead = await page.evaluate(
      (t) => new Date(Date.parse(t) + 6 * 3_600_000).toISOString(),
      (await page.locator(".meteogram-icons > span").first().getAttribute("data-hour"))!,
    );
    const label = await page.evaluate(
      (iso) =>
        new Date(iso).toLocaleTimeString("en-US", {
          hour: "numeric",
          timeZone: "America/Los_Angeles",
        }),
      ahead,
    );
    await expect(page.locator(".next48-readout")).toContainText(`${label}:`);
    expect(hour(await chart.getAttribute("aria-valuetext"))).not.toBe(hour(first));
    await chart.press("PageUp");
    await expect(chart).toHaveAttribute("aria-valuenow", "0");
    expect(await blocking(page)).toEqual([]);
  });

  test("night is shaded from civil dusk", async ({ page }) => {
    const models = everything(-120);
    await signedIn(page, models);
    await page.goto("/");
    const dusk = (models["almanac.json"] as Almanac).days[0].sun.civil_dusk;
    await expect(page.locator(".chart-night").first()).toHaveAttribute(
      "data-start",
      new Date(dusk).toISOString(),
    );
    await expect(page.locator(".chart-now")).toHaveCount(1);
    await expect(page.locator('.chart-rain[data-level="3"]')).toHaveCount(1);
  });

  test("a pointer drag is announced politely and the table is there", async ({ page }) => {
    await signedIn(page, everything(-120));
    await page.goto("/");
    const svg = page.locator(".next48-chart svg");
    const box = (await svg.boundingBox())!;
    // A finger drag, as pointer events (the emulated phone has no mouse).
    const at = (f: number) => ({
      clientX: box.x + box.width * f,
      clientY: box.y + 40,
      pointerId: 7,
      pointerType: "touch",
      isPrimary: true,
      buttons: 1,
    });
    await svg.dispatchEvent("pointerdown", at(0.2));
    for (let f = 0.25; f <= 0.8; f += 0.05) await svg.dispatchEvent("pointermove", at(f));
    const live = page.getByTestId("next48-announce");
    await expect(live).toHaveAttribute("aria-live", "polite");
    // It settles on where the pointer stopped, matching the slider's value.
    await expect
      .poll(
        async () =>
          (await live.textContent()) === (await page.locator(".next48-readout").textContent()),
      )
      .toBe(true);
    await page.locator(".next48").getByText("Show as table").click();
    await expect(page.locator(".next48 .chart-table tbody tr")).toHaveCount(48);
    expect(await blocking(page)).toEqual([]);
  });

  test("night theme passes axe", async ({ page }) => {
    await signedIn(page, everything(-120));
    await page.addInitScript(() => localStorage.setItem("lw.theme", "Night"));
    await page.goto("/");
    await expect(page.locator("html")).toHaveAttribute("data-theme", "night");
    await expect(page.locator(".chart-temp")).toBeVisible();
    expect(await blocking(page)).toEqual([]);
  });
});
