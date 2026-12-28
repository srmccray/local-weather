import { expect, test, type Page } from "./test";
import { almanacJson, blocking, everything, nowJson, signedIn } from "./models";

/** The dashboard at a point in the fixture day, minutes from civil dusk. */
async function at(page: Page, duskAgo: number, description = "Mostly Cloudy") {
  const now = nowJson(5);
  now.stations.K0S9.description = description;
  await signedIn(page, {
    ...everything(duskAgo),
    "now.json": now,
    "almanac.json": almanacJson(duskAgo),
  });
  await page.goto("/");
  await expect(page.locator(".hero-temp")).toBeVisible();
  return page.locator(".hero-sky");
}

test.describe("US-0063 living sky", () => {
  for (const [phase, duskAgo] of [
    ["dawn", -538],
    ["day", -287],
    ["dusk", -36],
    ["night", 10],
  ] as const) {
    test(`the sky follows the sun: ${phase}`, async ({ page }) => {
      const hero = await at(page, duskAgo);
      await expect(hero).toHaveAttribute("data-sky", phase);
      const top = await hero.evaluate((el) =>
        getComputedStyle(el).getPropertyValue("--hero-sky-top"),
      );
      expect(top).not.toBe("transparent");
      expect(await hero.evaluate((el) => getComputedStyle(el).backgroundImage)).toContain(
        "gradient",
      );
      expect(await blocking(page)).toEqual([]);
    });
  }

  test("rain shows with motion, and is absent under reduced motion", async ({ page }) => {
    const hero = await at(page, -287, "Light Rain");
    await expect(hero).toHaveAttribute("data-precip", "rain");
    const layer = () =>
      hero.evaluate((el) => {
        const s = getComputedStyle(el, "::before");
        return { content: s.content, animation: s.animationName };
      });
    expect(await layer()).toEqual({ content: '""', animation: "hero-precip" });
    await page.emulateMedia({ reducedMotion: "reduce" });
    expect((await layer()).content).toBe("none");
  });

  test("a dry sky has no precipitation layer", async ({ page }) => {
    const hero = await at(page, -287, "Partly Cloudy");
    await expect(hero).not.toHaveAttribute("data-precip");
  });
});

test.describe("US-0064 today in a sentence", () => {
  test("the hero says what matters next, in the owner's units", async ({ page }) => {
    const now = nowJson(5);
    const at = (h: number) => new Date(Date.now() + h * 3_600_000).toISOString();
    await signedIn(page, {
      ...everything(-287),
      "now.json": {
        ...now,
        summary: {
          clauses: [
            { kind: "rain_start", at: at(5), value: null, until: null },
            { kind: "gust", at: at(14), value: 13.4, until: null },
          ],
          generated_from: null,
        },
      },
    });
    await page.goto("/");
    const sentence = page.locator(".hero-summary");
    await expect(sentence).toContainText(/^Rain from about \d+ (AM|PM)/);
    await expect(sentence).toContainText("Gusts to 30 mph");
    await page.getByRole("button", { name: "Profile and settings" }).click();
    await page.getByRole("button", { name: "Metric" }).click();
    await expect(sentence).toContainText("Gusts to 13 m/s");
  });
});

test.describe("US-0081 frost tonight", () => {
  for (const scheme of ["light", "dark"] as const) {
    test(`the hero warns of frost on a clear, calm night (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      const now = nowJson(5);
      const at = new Date(Date.now() + 6 * 3_600_000).toISOString();
      const detail = { level: "light", low_c: -1.1, clear_calm: true, white: true };
      await signedIn(page, {
        ...everything(-287),
        "now.json": {
          ...now,
          summary: {
            clauses: [{ kind: "frost", at, value: "light", until: null, detail }],
            generated_from: null,
          },
          frost: { ...detail, start: at, night_start: at, night_end: at },
        },
      });
      await page.goto("/");
      const sentence = page.locator(".hero-summary");
      await expect(sentence).toHaveText(
        /^Frost likely after \d+ (AM|PM) \(low 30°F, clear and calm\)\.$/,
      );
      await page.getByRole("button", { name: "Profile and settings" }).click();
      await page.getByRole("button", { name: "Metric" }).click();
      await expect(sentence).toContainText("(low -1°C, clear and calm)");
      expect(await blocking(page)).toEqual([]);
    });
  }
});
