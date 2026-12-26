import { expect, test, type BrowserContext, type Page } from "@playwright/test";
import { everything, owner } from "./models";
import { openProfile } from "./menus";

// Routes on the context, not the page, so the service worker's own fetches are stubbed too.
async function serve(context: BrowserContext, models: Record<string, unknown>, status = 200) {
  await context.route("**/api/v1/auth/me", (route) =>
    status === 200
      ? route.fulfill({ json: owner })
      : route.fulfill({ status, json: { detail: "signed out" } }),
  );
  await context.route("**/api/v1/auth/refresh", (route) =>
    route.fulfill({ status: 401, json: { detail: "no" } }),
  );
  await context.route("**/api/v1/auth/resume**", (route) => route.fulfill({ status: 204 }));
  await context.route("**/data/*.json", (route) => {
    if (status !== 200) return route.fulfill({ status: 401, json: { detail: "signed out" } });
    const name = new URL(route.request().url()).pathname.split("/").pop() ?? "";
    return name in models
      ? route.fulfill({ json: models[name] })
      : route.fulfill({ status: 404, body: "" });
  });
}

/** Load once, wait for the worker to take control, then reload so the read models go through it. */
async function loadOnline(page: Page, context: BrowserContext) {
  await serve(context, everything(-30));
  await page.goto("/");
  await expect(page.locator(".hero-temp")).toBeVisible();
  await page.evaluate(async () => {
    await navigator.serviceWorker.ready;
    if (!navigator.serviceWorker.controller) {
      await new Promise((resolve) =>
        navigator.serviceWorker.addEventListener("controllerchange", resolve, { once: true }),
      );
    }
  });
  await page.reload();
  await expect(page.locator(".hero-temp")).toBeVisible();
}

test.describe("US-0020 installable PWA", () => {
  test("offline launch shows the last snapshot", async ({ page, context }) => {
    await loadOnline(page, context);
    const temp = await page.locator(".hero-temp").textContent();
    await context.unrouteAll({ behavior: "ignoreErrors" });
    await context.setOffline(true);
    await page.reload();
    await expect(page.getByRole("status").filter({ hasText: "Offline" })).toHaveText(
      /^Offline · showing data from \d\d:\d\d$/,
    );
    await expect(page.locator(".hero-temp")).toHaveText(temp ?? "");
    await expect(page.getByRole("heading", { level: 1 })).toContainText("Greenbank, WA");
  });

  test("a lost session is never served from cache", async ({ page, context }) => {
    await loadOnline(page, context);
    await context.unrouteAll({ behavior: "ignoreErrors" });
    await serve(context, {}, 401);
    await page.reload();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("Signing you in…");
    await expect(page.locator(".hero-temp")).toHaveCount(0);
    expect(await page.evaluate(() => caches.keys())).toEqual([]);
    expect(await page.evaluate(() => localStorage.getItem("lw-owner"))).toBeNull();
  });

  test("sign out leaves no weather behind", async ({ page, context }) => {
    await loadOnline(page, context);
    expect((await page.evaluate(() => caches.keys())).length).toBeGreaterThan(0);
    await context.route("**/api/v1/auth/logout", (route) => route.fulfill({ status: 204 }));
    await openProfile(page);
    await page.getByRole("button", { name: "Sign out" }).click();
    await expect
      .poll(() =>
        page.evaluate(() => caches.keys().then((k) => k.filter((n) => n.startsWith("lw-")))),
      )
      .toEqual([]);
    expect(await page.evaluate(() => localStorage.getItem("lw-owner"))).toBeNull();
  });

  test("the app is installable", async ({ page, request }) => {
    await serve(page.context(), everything(-30));
    await page.goto("/");
    const link = page.locator('link[rel="manifest"]');
    await expect(link).toHaveAttribute("crossorigin", "use-credentials");
    const manifest = await (await request.get("/manifest.webmanifest")).json();
    expect(manifest).toMatchObject({ display: "standalone", start_url: "/", scope: "/" });
    const purposes = manifest.icons.map((i: { purpose: string }) => i.purpose);
    expect(purposes).toContain("maskable");
    for (const icon of manifest.icons) {
      const response = await request.get(icon.src);
      expect(response.status()).toBe(200);
      const png = await response.body();
      const [w, h] = [png.readUInt32BE(16), png.readUInt32BE(20)];
      expect(`${w}x${h}`).toBe(icon.sizes);
    }
    const sw = await request.get("/sw.js");
    expect(sw.status()).toBe(200);
    expect(sw.headers()["content-type"]).toContain("javascript");
  });
});
