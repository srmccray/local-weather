import { blocking, everything, signedIn } from "./models";
import { expect, test, type Page } from "./test";

async function load(page: Page) {
  await signedIn(page, everything(-120));
  await page.goto("/");
  await expect(page.locator(".hero-temp")).toBeVisible();
}

async function pick(page: Page, label: string) {
  await page.getByRole("button", { name: "Profile and settings" }).click();
  await page.getByRole("group", { name: "Backdrop" }).getByRole("button", { name: label }).click();
  await page.keyboard.press("Escape");
}

test.describe("US-0091 choose a backdrop", () => {
  test("Minimal on first visit; Live sky survives a reload", async ({ page }) => {
    await load(page);
    await expect(page.locator("html")).toHaveAttribute("data-backdrop", "minimal");
    await expect(page.locator(".ambient-backdrop")).toHaveCount(0);
    await pick(page, "Live sky");
    await expect(page.locator(".ambient-backdrop .aura")).toHaveCount(3);
    await page.reload();
    await expect(page.locator(".hero-temp")).toBeVisible();
    await expect(page.locator(".ambient-backdrop")).toHaveAttribute("data-backdrop", "live-sky");
    await expect(page.locator("html")).toHaveAttribute("data-backdrop", "live-sky");
    // The layer is decorative and behind everything.
    const layer = page.locator(".ambient-backdrop");
    await expect(layer).toHaveAttribute("aria-hidden", "true");
    expect(await layer.evaluate((el) => getComputedStyle(el).zIndex)).toBe("-1");
    await pick(page, "Minimal");
    await expect(page.locator(".ambient-backdrop")).toHaveCount(0);
  });

  for (const scheme of ["light", "dark"] as const) {
    test(`axe passes with Live sky (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      await page.addInitScript(() => localStorage.setItem("lw_backdrop", "live-sky"));
      await load(page);
      await expect(page.locator(".ambient-backdrop .aura")).toHaveCount(3);
      const plate = await page
        .locator(".section-title")
        .first()
        .evaluate((el) => getComputedStyle(el).backgroundColor);
      expect(plate).not.toBe("rgba(0, 0, 0, 0)");
      expect(await blocking(page)).toEqual([]);
    });
  }

  test("nothing animates under reduced motion", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.addInitScript(() => localStorage.setItem("lw_backdrop", "live-sky"));
    await load(page);
    await expect(page.locator(".ambient-backdrop .aura")).toHaveCount(3);
    const running = await page.evaluate(() =>
      document
        .getAnimations()
        .map((a) => (a as CSSAnimation).animationName ?? "")
        .filter((n) => n.startsWith("aura")),
    );
    expect(running).toEqual([]);
  });

  test("the auras drift with transform only, and pause while hidden", async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem("lw_backdrop", "live-sky"));
    await load(page);
    const names = await page.evaluate(() =>
      document
        .getAnimations()
        .map((a) => (a as CSSAnimation).animationName ?? "")
        .filter((n) => n.startsWith("aura")),
    );
    expect(names.sort()).toEqual(["aura-drift-a", "aura-drift-b", "aura-drift-c"]);
    await page.evaluate(() => {
      Object.defineProperty(document, "visibilityState", { value: "hidden", configurable: true });
      document.dispatchEvent(new Event("visibilitychange"));
    });
    await expect(page.locator(".ambient-backdrop")).toHaveAttribute("data-paused", "true");
  });

  for (const scheme of ["light", "dark"] as const) {
    test(`Seasons leans the auras toward the season, with axe (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      await load(page);
      await pick(page, "Live sky");
      const layer = page.locator(".ambient-backdrop");
      const sky = await layer.getAttribute("style");
      await pick(page, "Seasons");
      await expect(layer).toHaveAttribute("data-backdrop", "seasons");
      await expect(layer.locator(".aura")).toHaveCount(3);
      expect(await layer.getAttribute("style")).not.toBe(sky);
      expect(await blocking(page)).toEqual([]);
      await page.reload();
      await expect(page.locator(".ambient-backdrop")).toHaveAttribute("data-backdrop", "seasons");
    });
  }

  test("Seasons draws still hills in the season's colour", async ({ page }) => {
    const fill = async (iso: string) => {
      await page.clock.setFixedTime(new Date(iso));
      await page.addInitScript(() => localStorage.setItem("lw_backdrop", "seasons"));
      await load(page);
      const hills = page.locator(".ambient-backdrop .season-hills path");
      await expect(hills).toHaveCount(2);
      return hills.first().evaluate((el) => getComputedStyle(el).fill);
    };
    const june = await fill("2027-06-21T20:00:00Z");
    const december = await fill("2027-12-21T20:00:00Z");
    expect(june).not.toBe(december);
    const moving = await page.evaluate(() =>
      document
        .getAnimations()
        .filter((a) => (a.effect as KeyframeEffect)?.target?.closest(".season-hills")),
    );
    expect(moving).toHaveLength(0);
  });

  const tidesAt = (kind: "high" | "low") => {
    const at = (h: number) => new Date(Date.now() + h * 3_600_000).toISOString();
    const other = kind === "high" ? "low" : "high";
    const height = (k: string) => (k === "high" ? 3.2 : 0.4);
    return {
      schema: 1,
      generated_at: new Date().toISOString(),
      station: "9447905",
      king_threshold_m: 3.5,
      water_level: null,
      extremes: [
        { time: at(-6), height_m: height(other), kind: other, king: false },
        { time: at(0), height_m: height(kind), kind, king: false },
        { time: at(6), height_m: height(other), kind: other, king: false },
      ],
    };
  };

  for (const [kind, level] of [
    ["high", "1.000"],
    ["low", "0.000"],
  ] as const) {
    test(`Tideline sits at the ${kind} of its range`, async ({ page }) => {
      await page.addInitScript(() => localStorage.setItem("lw_backdrop", "tideline"));
      await signedIn(page, { ...everything(-120), "tides.json": tidesAt(kind) });
      await page.goto("/");
      const layer = page.locator('.ambient-backdrop[data-backdrop="tideline"]');
      await expect(layer.locator("svg.wave")).toHaveCount(3);
      await expect(layer).toHaveAttribute("data-level", level);
      const style = (await layer.locator(".tide-waves").getAttribute("style")) ?? "";
      const shift = Number(/translateY\(([\d.]+)vh\)/.exec(style)?.[1]);
      expect(shift).toBeCloseTo(kind === "high" ? 0 : 12, 2);
    });
  }

  test("rough water raises the Tideline waves, and wind quickens them", async ({ page }) => {
    const sea = async (waveM: number, windMs: number) => {
      const models = everything(-120);
      const marine = structuredClone(models["marine.json"]) as { hours: object[] };
      marine.hours = marine.hours.map((h) => ({ ...h, wave_height_m: waveM }));
      const now = structuredClone(models["now.json"]) as {
        primary: string;
        stations: Record<string, { wind_speed_ms: number }>;
      };
      now.stations[now.primary].wind_speed_ms = windMs;
      await page.addInitScript(() => localStorage.setItem("lw_backdrop", "tideline"));
      await signedIn(page, { ...models, "marine.json": marine, "now.json": now });
      await page.goto("/");
      const layer = page.locator('.ambient-backdrop[data-backdrop="tideline"]');
      await expect(layer.locator("svg.wave")).toHaveCount(3);
      const box = await layer.locator(".wave-front path").evaluate((p) => p.getAttribute("d"));
      const style = (await layer.locator(".tide-waves").getAttribute("style")) ?? "";
      return { amplitude: await layer.getAttribute("data-amplitude"), path: box, style };
    };
    const calm = await sea(0.1, 1);
    const rough = await sea(1.8, 14);
    expect(Number(rough.amplitude)).toBeGreaterThan(Number(calm.amplitude));
    expect(rough.path).not.toBe(calm.path);
    expect(calm.style).toContain("--wave-drift: 38.4s");
    expect(rough.style).toContain("--wave-drift: 17.6s");
  });

  for (const scheme of ["light", "dark"] as const) {
    test(`axe passes with Tideline, and it is still under reduced motion (${scheme})`, async ({
      page,
    }) => {
      await page.emulateMedia({ colorScheme: scheme, reducedMotion: "reduce" });
      await page.addInitScript(() => localStorage.setItem("lw_backdrop", "tideline"));
      await load(page);
      await expect(page.locator(".ambient-backdrop svg.wave")).toHaveCount(3);
      const waves = await page.evaluate(() =>
        document
          .getAnimations()
          .map((a) => (a as CSSAnimation).animationName ?? "")
          .filter((n) => n.startsWith("wave")),
      );
      expect(waves).toEqual([]);
      expect(await blocking(page)).toEqual([]);
    });
  }
});
