import { describe, expect, it } from "vitest";
import { cacheable, cacheName, route, shellAssets, SHELL_FILES, stale } from "./strategy";
import { gateOnFailure, offlineNotice, rememberedOwner } from "./snapshot";

const ORIGIN = "https://weather.example.test";
const at = (path: string, origin = ORIGIN) => new URL(path, origin);

describe("service-worker routes (TASK-0020)", () => {
  it.each([
    ["/", "navigate", "network-first"],
    ["/history?x=1", "navigate", "network-first"],
    ["/data/now.json", "cors", "network-first"],
    ["/data/climate.json", "same-origin", "network-first"],
    ["/data/nested/now.json", "cors", "bypass"],
    ["/data/now.txt", "cors", "bypass"],
    ["/assets/index-1O6e7dwT.js", "no-cors", "cache-first"],
    ["/manifest.webmanifest", "cors", "cache-first"],
    ["/icons/icon-192.png", "no-cors", "cache-first"],
    ["/icons/other.png", "no-cors", "bypass"],
    ["/api/v1/auth/me", "cors", "bypass"],
    ["/api/v1/auth/resume", "navigate", "bypass"],
    ["/healthz", "cors", "bypass"],
    ["/sw.js", "same-origin", "bypass"],
    ["/robots.txt", "no-cors", "bypass"],
  ])("GET %s (%s) is %s", (path, mode, strategy) => {
    expect(route(at(path), "GET", mode, ORIGIN)).toBe(strategy);
  });

  it("never handles writes or other origins", () => {
    for (const method of ["POST", "PUT", "PATCH", "DELETE", "HEAD"]) {
      expect(route(at("/data/now.json"), method, "cors", ORIGIN)).toBe("bypass");
    }
    expect(route(at("/assets/a.js", "https://tiles.example.test"), "GET", "no-cors", ORIGIN)).toBe(
      "bypass",
    );
  });

  it("is total, and /api is always bypassed", () => {
    const paths = [
      "/",
      "/api",
      "/api/",
      "/api/v1/x",
      "/data/a.json",
      "/assets/",
      "/x",
      ...SHELL_FILES,
    ];
    for (const path of paths) {
      for (const method of ["GET", "POST"]) {
        for (const mode of ["navigate", "cors", "no-cors", "same-origin"]) {
          const s = route(at(path), method, mode, ORIGIN);
          expect(["network-first", "cache-first", "bypass"]).toContain(s);
          if (path.startsWith("/api/")) expect(s).toBe("bypass");
        }
      }
    }
  });

  it.each([
    [200, "basic", false, true],
    [200, "basic", true, false],
    [200, "cors", false, false],
    [200, "opaque", false, false],
    [0, "opaqueredirect", false, false],
    [302, "basic", false, false],
    [401, "basic", false, false],
    [204, "basic", false, false],
    [503, "basic", false, false],
  ] as const)("status %s type %s redirected %s cacheable %s", (status, type, redirected, ok) => {
    expect(cacheable(status, type, redirected)).toBe(ok);
  });

  it("finds the shell's hashed assets once each", () => {
    const html = `<script type="module" crossorigin src="/assets/index-1O6e7dwT.js"></script>
      <link rel="stylesheet" crossorigin href="/assets/index-DBQPM2-0.css">
      <link rel="modulepreload" href="/assets/index-1O6e7dwT.js"><img src="/assets/x.png">`;
    expect(shellAssets(html)).toEqual(["/assets/index-1O6e7dwT.js", "/assets/index-DBQPM2-0.css"]);
    expect(shellAssets("<html></html>")).toEqual([]);
  });

  it("names a cache per build and finds the old ones", () => {
    expect(cacheName("abc")).toBe("lw-shell-abc");
    expect(stale(["lw-shell-old", "lw-shell-abc", "other", "lw-x"], "lw-shell-abc")).toEqual([
      "lw-shell-old",
      "lw-x",
    ]);
  });
});

describe("offline gate decisions (TASK-0020)", () => {
  it.each([
    ['{"sub":"abc"}', { sub: "abc" }],
    ['{"sub":"abc","email":"x"}', { sub: "abc" }],
    ['{"sub":""}', null],
    ['{"sub":5}', null],
    ["null", null],
    ['"abc"', null],
    ["{", null],
    [null, null],
    ["", null],
  ])("remembered owner %s is %j", (raw, owner) => {
    expect(rememberedOwner(raw)).toEqual(owner);
  });

  it("opens offline only on a network failure with a remembered owner", () => {
    const owner = { sub: "abc" };
    expect(gateOnFailure(new TypeError("Failed to fetch"), true, owner)).toBe("offline");
    expect(gateOnFailure(new Error("503"), false, owner)).toBe("offline");
    expect(gateOnFailure(new Error("503"), true, owner)).toBe("unavailable");
    expect(gateOnFailure(new TypeError("Failed to fetch"), false, null)).toBe("unavailable");
  });

  it.each([
    ["2026-12-25T15:40:00Z", "Offline · showing data from 07:40"],
    ["2026-12-24T23:05:00Z", "Offline · showing data from Dec 24, 15:05"],
    [null, "Offline · showing saved data"],
    ["not a time", "Offline · showing saved data"],
  ])("snapshot %s reads %s", (generatedAt, text) => {
    const now = new Date("2026-12-25T20:00:00Z");
    expect(offlineNotice(generatedAt, now, "America/Los_Angeles")).toBe(text);
  });

  it("uses the zone's date, not UTC's", () => {
    // 07:30 UTC on the 26th is still the 25th in Los Angeles.
    const now = new Date("2026-12-26T07:30:00Z");
    expect(offlineNotice("2026-12-26T02:00:00Z", now, "America/Los_Angeles")).toBe(
      "Offline · showing data from 18:00",
    );
    expect(offlineNotice("2026-12-26T02:00:00Z", now, "Asia/Tokyo")).toBe(
      "Offline · showing data from 11:00",
    );
  });
});
