// Pure service-worker policy (TASK-0020). Imported only by sw.ts, so the worker never
// shares a chunk with the app.

export type Strategy = "network-first" | "cache-first" | "bypass";

/** The cache prefix; sign-out deletes every cache that starts with it. */
export const CACHE_PREFIX = "lw-";
export const SHELL_FILES = [
  "/",
  "/manifest.webmanifest",
  "/icons/icon-192.png",
  "/icons/icon-512.png",
  "/icons/icon-maskable-512.png",
  "/icons/apple-touch-icon.png",
  "/icons/favicon.svg",
];

/** How the worker answers a request. ``origin`` is the worker's own origin. */
export function route(url: URL, method: string, mode: string, origin: string): Strategy {
  if (method !== "GET" || url.origin !== origin) return "bypass";
  const path = url.pathname;
  if (path.startsWith("/api/") || path === "/healthz" || path === "/sw.js") return "bypass";
  if (path.startsWith("/assets/")) return "cache-first";
  if (/^\/data\/[^/]+\.json$/.test(path)) return "network-first";
  if (mode === "navigate") return "network-first";
  if (SHELL_FILES.includes(path)) return "cache-first";
  return "bypass";
}

/**
 * Only a plain 200 from this origin is stored. The edge gate's 302 to sign-in and its 401
 * on /data/* must reach the app every time, so a lost session is never hidden by a cache.
 */
export function cacheable(status: number, type: string, redirected: boolean): boolean {
  return status === 200 && type === "basic" && !redirected;
}

/** The hashed /assets/* files that index.html loads, for the install-time shell cache. */
export function shellAssets(html: string): string[] {
  const found = html.match(/\/assets\/[A-Za-z0-9._-]+\.(?:js|css)/g) ?? [];
  return [...new Set(found)];
}

/** One cache per build, so an old worker's files are removed when a new one activates. */
export function cacheName(build: string): string {
  return `${CACHE_PREFIX}shell-${build}`;
}

export function stale(names: string[], current: string): string[] {
  return names.filter((n) => n.startsWith(CACHE_PREFIX) && n !== current);
}
