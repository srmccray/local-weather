import { expect, test } from "./test";
import { everything, signedIn } from "./models";

// Read models are stubbed per page, so the worker must not answer them first.
test.use({ serviceWorkers: "block" });

type Lab = { lcp: number; cls: number; longAfterLoad: number[]; shifts: string[] };

test.describe("US-0073 lab performance", () => {
  test("LCP, CLS and long tasks on a throttled phone", async ({ page, browserName }) => {
    test.skip(browserName !== "chromium", "CPU and network throttling need CDP");
    const cdp = await page.context().newCDPSession(page);
    await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
    // Lighthouse's slow 4G: 150 ms RTT, 1.6 Mbps down, 750 kbps up.
    await cdp.send("Network.emulateNetworkConditions", {
      offline: false,
      latency: 150,
      downloadThroughput: (1.6 * 1024 * 1024) / 8,
      uploadThroughput: (750 * 1024) / 8,
    });
    await page.addInitScript(() => {
      const lab = {
        lcp: 0,
        cls: 0,
        longAfterLoad: [] as number[],
        loaded: false,
        shifts: [] as string[],
      };
      (window as unknown as { __lab: typeof lab }).__lab = lab;
      addEventListener("load", () => (lab.loaded = true));
      new PerformanceObserver((list) => {
        for (const e of list.getEntries()) lab.lcp = e.startTime;
      }).observe({ type: "largest-contentful-paint", buffered: true });
      new PerformanceObserver((list) => {
        for (const e of list.getEntries() as (PerformanceEntry & {
          value: number;
          hadRecentInput: boolean;
          sources?: {
            node: Node | null;
            previousRect: DOMRectReadOnly;
            currentRect: DOMRectReadOnly;
          }[];
        })[]) {
          if (e.hadRecentInput) continue;
          lab.cls += e.value;
          // Name what moved, so a CLS failure says why (SPIKE-0100).
          for (const s of e.sources ?? []) {
            const el = s.node as Element | null;
            const label =
              el?.getAttribute("aria-label") ?? el?.querySelector("h2, h3")?.textContent;
            const name = el
              ? `${el.tagName.toLowerCase()}.${[...el.classList].join(".")}[${label ?? ""}]`
              : "?";
            const [p, c] = [s.previousRect, s.currentRect];
            lab.shifts.push(
              `${e.value.toFixed(3)} ${name} y${Math.round(p.y)}→${Math.round(c.y)} h${Math.round(p.height)}→${Math.round(c.height)}`,
            );
          }
        }
      }).observe({ type: "layout-shift", buffered: true });
      new PerformanceObserver((list) => {
        for (const e of list.getEntries()) if (lab.loaded) lab.longAfterLoad.push(e.duration);
      }).observe({ type: "longtask", buffered: true });
    });
    await signedIn(page, everything(-120));
    await page.goto("/");
    await expect(page.locator(".hero-temp")).toBeVisible({ timeout: 20_000 });
    await page.waitForTimeout(3_000);
    const lab = await page.evaluate(() => (window as unknown as { __lab: Lab }).__lab);
    console.log(
      `lab: LCP ${Math.round(lab.lcp)} ms, CLS ${lab.cls.toFixed(3)}, long tasks after load ${JSON.stringify(lab.longAfterLoad.map(Math.round))}`,
    );
    expect(lab.lcp).toBeGreaterThan(0);
    expect(lab.lcp).toBeLessThan(2_000);
    expect(lab.cls, `layout shifts: ${lab.shifts.join("; ")}`).toBeLessThan(0.05);
    expect(lab.longAfterLoad.filter((d) => d > 200)).toEqual([]);
  });
});
