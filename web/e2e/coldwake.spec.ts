import { expect, test } from "@playwright/test";
import { blocking, everything, owner } from "./models";

test.describe("US-0020 cold wake", () => {
  for (const scheme of ["light", "dark"] as const) {
    test(`skeletons render before a slow session answers, then the dashboard (${scheme})`, async ({
      page,
    }) => {
      await page.emulateMedia({ colorScheme: scheme });
      const models = everything(-30);
      let answer: () => void = () => undefined;
      const answered = new Promise<void>((resolve) => (answer = resolve));
      await page.route("**/api/v1/auth/me", async (route) => {
        await answered;
        await route.fulfill({ json: owner });
      });
      await page.route("**/data/*.json", (route) => {
        const name = new URL(route.request().url()).pathname.split("/").pop() ?? "";
        return name in models
          ? route.fulfill({ json: models[name as keyof typeof models] })
          : route.fulfill({ status: 404, body: "" });
      });
      const started = Date.now();
      await page.goto("/", { waitUntil: "commit" });
      const skeleton = page.getByLabel("Loading current conditions");
      await expect(skeleton).toBeVisible();
      const shown = Date.now() - started;
      await expect(page.getByRole("main")).toHaveAttribute("aria-busy", "true");
      await expect(page.getByText("Greenbank, WA")).toHaveCount(0);
      expect(await blocking(page)).toEqual([]);
      // The 2-second wake: the skeleton stays until the session answers.
      await page.waitForTimeout(Math.max(0, 2000 - shown));
      await expect(skeleton).toBeVisible();
      answer();
      await expect(page.locator(".hero-temp")).toBeVisible();
      await expect(skeleton).toHaveCount(0);
    });
  }
});
