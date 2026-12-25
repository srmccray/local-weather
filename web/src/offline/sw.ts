/// <reference lib="webworker" />
// The service worker (TASK-0020), built to /sw.js. Policy lives in strategy.ts.
import { cacheable, cacheName, route, shellAssets, SHELL_FILES, stale } from "./strategy";

declare const self: ServiceWorkerGlobalScope;

const CACHE = cacheName(__BUILD_ID__);

self.addEventListener("install", (event) => {
  event.waitUntil(
    (async () => {
      const cache = await caches.open(CACHE);
      const index = await fetch("/", { cache: "no-cache", redirect: "manual" });
      if (!cacheable(index.status, index.type, index.redirected)) return;
      await cache.put("/", index.clone());
      const files = [...SHELL_FILES.filter((f) => f !== "/"), ...shellAssets(await index.text())];
      await Promise.all(
        files.map(async (file) => {
          const response = await fetch(file, { redirect: "manual" }).catch(() => null);
          if (response && cacheable(response.status, response.type, response.redirected)) {
            await cache.put(file, response);
          }
        }),
      );
      await self.skipWaiting();
    })(),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      await Promise.all(stale(await caches.keys(), CACHE).map((name) => caches.delete(name)));
      await self.clients.claim();
    })(),
  );
});

async function store(request: Request, response: Response): Promise<void> {
  if (cacheable(response.status, response.type, response.redirected)) {
    const cache = await caches.open(CACHE);
    await cache.put(request.mode === "navigate" ? "/" : request, response.clone());
  }
}

async function networkFirst(request: Request): Promise<Response> {
  try {
    const response = await fetch(request);
    await store(request, response);
    return response;
  } catch (error) {
    // Only a network error falls back; a 401, 302 or 5xx is the app's to handle.
    const cached = await caches.match(request.mode === "navigate" ? "/" : request);
    if (cached) return cached;
    throw error;
  }
}

async function cacheFirst(request: Request): Promise<Response> {
  const cached = await caches.match(request);
  if (cached) return cached;
  const response = await fetch(request);
  await store(request, response);
  return response;
}

self.addEventListener("fetch", (event) => {
  const { request } = event;
  const strategy = route(new URL(request.url), request.method, request.mode, self.location.origin);
  if (strategy === "bypass") return;
  event.respondWith(strategy === "cache-first" ? cacheFirst(request) : networkFirst(request));
});
