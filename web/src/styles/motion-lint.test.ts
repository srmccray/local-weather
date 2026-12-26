import { describe, expect, it } from "vitest";

/** Every stylesheet, as text (Vite's raw glob; no Node APIs in the web project). */
const sheets = import.meta.glob("./*.css", { query: "?raw", import: "default", eager: true });

/** Properties that force layout when animated; motion must use transform and opacity. */
const LAYOUT =
  /^(width|height|top|right|bottom|left|inset|margin|padding|min-|max-|font-size|line-height|border-width|grid|flex)/;

export function keyframeBlocks(css: string): { name: string; body: string }[] {
  const out: { name: string; body: string }[] = [];
  const re = /@keyframes\s+([\w-]+)\s*\{/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(css))) {
    let depth = 1;
    let i = re.lastIndex;
    while (depth > 0 && i < css.length) {
      if (css[i] === "{") depth += 1;
      if (css[i] === "}") depth -= 1;
      i += 1;
    }
    out.push({ name: m[1], body: css.slice(re.lastIndex, i - 1) });
  }
  return out;
}

export function animatedLayoutProps(body: string): string[] {
  return [...body.matchAll(/([a-z-]+)\s*:/g)].map((m) => m[1]).filter((p) => LAYOUT.test(p));
}

/** `transition` lists that name a layout property (allow-discrete display/overlay are fine). */
export function transitionedLayoutProps(css: string): string[] {
  return [...css.matchAll(/transition(?:-property)?\s*:\s*([^;]+);/g)]
    .flatMap((m) => m[1].split(","))
    .map((part) => part.trim().split(/\s+/)[0])
    .filter((p) => LAYOUT.test(p));
}

describe("motion touches only transform and opacity (TASK-0073)", () => {
  it("finds the stylesheets", () => {
    expect(Object.keys(sheets).length).toBeGreaterThan(10);
    // Vitest only loads raw CSS when `test.css.include` allows it; empty text would pass vacuously.
    for (const [name, css] of Object.entries(sheets))
      expect({ name, empty: css.length === 0 }).toEqual({ name, empty: false });
  });

  it.each(Object.entries(sheets))("%s animates no layout property", (_, css) => {
    for (const block of keyframeBlocks(css)) {
      expect({ [block.name]: animatedLayoutProps(block.body) }).toEqual({ [block.name]: [] });
    }
    expect(transitionedLayoutProps(css)).toEqual([]);
  });

  it("the lint catches what it should", () => {
    const bad = "@keyframes grow { from { width: 0; } to { width: 10px; transform: none } }";
    expect(keyframeBlocks(bad).map((b) => animatedLayoutProps(b.body))).toEqual([
      ["width", "width"],
    ]);
    expect(keyframeBlocks("@keyframes ok { to { opacity: 0.5 } }")[0]).toEqual({
      name: "ok",
      body: " to { opacity: 0.5 } ",
    });
    expect(transitionedLayoutProps("a { transition: height 1s, opacity 1s; }")).toEqual(["height"]);
    expect(
      transitionedLayoutProps("a { transition: opacity 1s, display 1s allow-discrete; }"),
    ).toEqual([]);
  });
});
