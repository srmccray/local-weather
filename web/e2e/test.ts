/**
 * Every spec imports `test` from here (TASK-0053): an automatic fixture fails any test whose
 * pages report a `securitypolicyviolation`, so every existing spec is also a CSP test.
 */
import { test as base, expect } from "@playwright/test";

export * from "@playwright/test";

type Recorder = { __cspViolations?: string[] };

export const test = base.extend<{ cspGuard: void }>({
  cspGuard: [
    async ({ context }, use) => {
      await context.addInitScript(() => {
        const w = window as unknown as Recorder;
        w.__cspViolations = [];
        document.addEventListener("securitypolicyviolation", (e) => {
          w.__cspViolations?.push(`${e.effectiveDirective} blocked ${e.blockedURI || "inline"}`);
        });
      });
      await use();
      const found: string[] = [];
      for (const page of context.pages()) {
        if (page.isClosed()) continue;
        const seen = await page
          .evaluate(() => (window as unknown as Recorder).__cspViolations ?? [])
          .catch(() => []);
        found.push(...seen);
      }
      expect(found, "Content-Security-Policy violations").toEqual([]);
    },
    { auto: true },
  ],
});
