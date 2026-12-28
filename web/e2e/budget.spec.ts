import { expect, test, type Page } from "./test";
import budget from "../budget.json" with { type: "json" };

const JS_ALLOWANCE = 25_000;
const CSS_ALLOWANCE = 10_000;

/** Gzipped size of a same-origin file, measured in the page (the web project has no Node APIs). */
async function gzipped(page: Page, path: string): Promise<number> {
  return page.evaluate(async (url) => {
    const body = await (await fetch(url, { cache: "no-store" })).blob();
    const stream = body.stream().pipeThrough(new CompressionStream("gzip"));
    return (await new Response(stream).arrayBuffer()).byteLength;
  }, path);
}

test.describe("US-0073 performance budget", () => {
  test("JS and CSS are within budget", async ({ page }) => {
    // Any light same-origin page gives fetch() an origin without booting the app.
    await page.goto("/manifest.webmanifest");
    const html = await (await page.request.get("/")).text();
    const scripts = [...html.matchAll(/<script[^>]+src="([^"]+\.js)"/g)].map((m) => m[1]);
    const styles = [...html.matchAll(/<link[^>]+href="([^"]+\.css)"/g)].map((m) => m[1]);
    expect(scripts.length).toBeGreaterThan(0);
    expect(styles.length).toBeGreaterThan(0);
    let js = 0;
    for (const s of [...scripts, "/sw.js"]) js += await gzipped(page, s);
    let css = 0;
    for (const s of styles) css += await gzipped(page, s);
    console.log(
      `budget: js ${js} B gzip (baseline ${budget.js_gzip_bytes}), css ${css} B gzip (baseline ${budget.css_gzip_bytes})`,
    );
    expect(js).toBeLessThanOrEqual(budget.js_gzip_bytes + JS_ALLOWANCE);
    expect(css).toBeLessThanOrEqual(budget.css_gzip_bytes + CSS_ALLOWANCE);
  });

  test("the Data explorer stays out of the entry bundle (US-0076)", async ({ page }) => {
    await page.goto("/manifest.webmanifest");
    const html = await (await page.request.get("/")).text();
    const entry = [...html.matchAll(/<(?:script|link)[^>]+(?:src|href)="([^"]+\.(?:js|css))"/g)];
    expect(entry.length).toBeGreaterThan(1);
    for (const [, path] of entry) {
      const text = await (await page.request.get(path)).text();
      // `lw-explorer` is the explorer's own class: present only in its lazy chunk.
      expect(text, path).not.toContain("lw-explorer");
      expect(text, path).not.toContain("explore-pickers");
    }
  });
});
