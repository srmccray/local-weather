import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

// The backend runs in test mode with the default issuer (http://127.0.0.1:8000), which
// these tests stub: no live identity-service or Google (ADR-0020).
const ISSUER = "http://127.0.0.1:8000";

/** Follow resume -> login -> issuer by hand (route handlers never see redirect hops). */
async function interceptSignIn(page: Page, hops: string[]) {
  await page.route("**/api/v1/auth/resume**", async (route) => {
    let url = route.request().url();
    hops.push(url);
    while (!url.startsWith(ISSUER)) {
      const response = await page.request.get(url, { maxRedirects: 0 });
      expect(response.status()).toBe(302);
      url = new URL(response.headers()["location"], url).toString();
      hops.push(url);
    }
    await route.fulfill({
      status: 200,
      contentType: "text/html",
      body: "<title>issuer</title><h1>Sign in</h1>",
    });
  });
}

async function recordWeatherPaints(page: Page) {
  await page.addInitScript(() => {
    if (location.origin !== "http://localhost:5173") return;
    new MutationObserver(() => {
      if ([...document.querySelectorAll("h2")].some((h) => h.textContent === "Now")) {
        localStorage.setItem("painted-weather", "yes");
      }
    }).observe(document, { childList: true, subtree: true });
  });
}

async function blocking(page: Page, tags: string[]) {
  const results = await new AxeBuilder({ page }).withTags(tags).analyze();
  return results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
}

test.describe("US-0040 session gate", () => {
  test("an anonymous visit is sent to sign-in and paints no weather", async ({ page }) => {
    const hops: string[] = [];
    await interceptSignIn(page, hops);
    await recordWeatherPaints(page);
    await page.goto("/history?unit=c");
    await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
    expect(new URL(hops[0]).search).toBe("?return_to=%2Fhistory%3Funit%3Dc");
    expect(new URL(hops[1]).pathname).toBe("/api/v1/auth/login");
    expect(new URL(hops[1]).searchParams.get("return_to")).toBe("/history?unit=c");
    const authorize = new URL(hops[2]);
    expect(authorize.origin + authorize.pathname).toBe(`${ISSUER}/oauth/authorize`);
    expect(authorize.searchParams.get("client_id")).toBe("local-weather-web");
    expect(authorize.searchParams.get("redirect_uri")).toBe(
      "http://localhost:5173/api/v1/auth/callback",
    );
    await page.goto("/healthz");
    expect(await page.evaluate(() => localStorage.getItem("painted-weather"))).toBeNull();
  });

  for (const scheme of ["light", "dark"] as const) {
    test(`the signing-in state passes WCAG AA checks (${scheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme });
      // 204 keeps the current document, so the gate's own screen stays up for the scan.
      await page.route("**/api/v1/auth/resume**", (route) => route.fulfill({ status: 204 }));
      await page.goto("/");
      await expect(page.getByRole("heading", { level: 1 })).toHaveText("Signing you in…");
      await expect(page.getByRole("status")).toHaveText("Taking you to sign-in.");
      await expect(page.getByText("Greenbank, WA")).toHaveCount(0);
      expect(await blocking(page, ["wcag2a", "wcag2aa"])).toEqual([]);
    });
  }
});
