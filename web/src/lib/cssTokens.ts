/** Read `tokens.css` as the browser would, for contrast tests (TASK-0062, TASK-0063). */

/** The `:root` declarations, as written. */
export function declarations(css: string): Map<string, string> {
  const root = /:root\s*\{([\s\S]*?)\n\}/.exec(css)![1].replace(/\/\*[\s\S]*?\*\//g, "");
  return new Map([...root.matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)].map((m) => [m[1], m[2].trim()]));
}

/** Resolve `var()` and `light-dark()` for one scheme, as the browser would. */
export function resolve(
  tokens: Map<string, string>,
  name: string,
  dark: boolean,
  depth = 0,
): string {
  if (depth > 10) throw new Error(`cycle at ${name}`);
  const raw = tokens.get(name);
  if (raw === undefined) throw new Error(`undefined token ${name}`);
  const v = /^var\((--[\w-]+)\)$/.exec(raw);
  if (v) return resolve(tokens, v[1], dark, depth + 1);
  const ld = /^light-dark\((.+)\)$/.exec(raw);
  if (ld) {
    const parts = ld[1].split(/,(?![^(]*\))/).map((s) => s.trim());
    return parts[dark ? 1 : 0];
  }
  return raw;
}
