import { expect, test } from "./test";
import { everything, signedIn } from "./models";

// TASK-0053: both servers send csp.json's policy, and the shared fixture catches violations.
test.describe("US-0053 content security policy", () => {
  test("the page is served with the policy and an injected inline script is refused", async ({
    page,
  }) => {
    await signedIn(page, everything(-120));
    const response = await page.goto("/");
    const csp = response?.headers()["content-security-policy"] ?? "";
    expect(csp).toContain("default-src 'self'");
    expect(csp).toContain("frame-ancestors 'none'");
    expect(csp).toContain("object-src 'none'");
    expect(csp).not.toContain("unsafe-inline");

    await page.evaluate(() => {
      const s = document.createElement("script");
      s.textContent = "window.__injected = true";
      document.head.append(s);
    });
    await expect
      .poll(() => page.evaluate(() => (window as { __cspViolations?: string[] }).__cspViolations))
      .toEqual(["script-src-elem blocked inline"]);
    expect(await page.evaluate(() => (window as { __injected?: boolean }).__injected)).toBeFalsy();
    // Proven: clear it so the guard fixture sees a clean page.
    await page.evaluate(() => ((window as { __cspViolations?: string[] }).__cspViolations = []));
  });
});
