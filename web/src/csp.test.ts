import { describe, expect, it } from "vitest";
import indexHtml from "../index.html?raw";
import { CSP_DIRECTIVES, cspHeader } from "../csp";

// TASK-0053: the policy is data; these checks keep it strict.
const ALLOWED = new Set([
  "default-src",
  "script-src",
  "style-src",
  "img-src",
  "connect-src",
  "worker-src",
  "manifest-src",
  "font-src",
  "object-src",
  "base-uri",
  "form-action",
  "frame-ancestors",
]);

describe("US-0053 content security policy", () => {
  it("uses only known directives, with no unsafe keywords or wildcards", () => {
    for (const [name, sources] of Object.entries(CSP_DIRECTIVES)) {
      expect(ALLOWED.has(name), name).toBe(true);
      for (const source of sources) {
        expect(source).not.toMatch(/unsafe-|\*/);
        expect(source).toMatch(/^('self'|'none'|data:|https:\/\/[a-z0-9.-]+)$/);
      }
    }
    expect(CSP_DIRECTIVES["object-src"]).toEqual(["'none'"]);
    expect(CSP_DIRECTIVES["frame-ancestors"]).toEqual(["'none'"]);
  });

  it("joins directives into one header, appending extra sources", () => {
    expect(cspHeader({ a: ["x"], b: ["y"] }, { b: ["z"] })).toBe("a x; b y z");
    expect(cspHeader()).toMatch(/^default-src 'self'; script-src 'self'; /);
  });

  it("index.html has no inline script or style", () => {
    const scripts = [...indexHtml.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/g)];
    expect(scripts.length).toBeGreaterThan(0);
    for (const [, attrs, body] of scripts) {
      expect(attrs).toMatch(/\bsrc=/);
      expect(body.trim()).toBe("");
    }
    expect(indexHtml).not.toMatch(/<style\b|\sstyle="/);
  });
});
