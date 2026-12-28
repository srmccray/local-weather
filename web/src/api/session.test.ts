import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  ApiError,
  apiFetch,
  fetchSession,
  logout,
  onSessionLost,
  readCsrfCookie,
  resumeUrl,
} from "./session";

const json = (body: unknown, status = 200) =>
  Promise.resolve(
    new Response(JSON.stringify(body), {
      status,
      headers: { "Content-Type": "application/json" },
    }),
  );

function setCsrf(value: string | null) {
  document.cookie =
    value === null
      ? "csrf_token=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/"
      : `csrf_token=${value}; path=/`;
}

beforeEach(() => setCsrf("tok%2B1"));
afterEach(() => {
  setCsrf(null);
  vi.unstubAllGlobals();
});

describe("owner session client (TASK-0007)", () => {
  it("coalesces concurrent 401s into one refresh and replays every caller", async () => {
    let refreshes = 0;
    let refreshed = false;
    const fetchMock = vi.fn<typeof fetch>((input) => {
      const url = String(input);
      if (url === "/api/v1/auth/refresh") {
        refreshes += 1;
        refreshed = true;
        return Promise.resolve(new Response(null, { status: 204 }));
      }
      return refreshed ? json({ url }) : json({ detail: "expired" }, 401);
    });
    vi.stubGlobal("fetch", fetchMock);
    const results = await Promise.all(
      ["/api/v1/a", "/api/v1/b", "/api/v1/c", "/api/v1/d"].map((p) => apiFetch<{ url: string }>(p)),
    );
    expect(refreshes).toBe(1);
    expect(results.map((r) => r.url)).toEqual(["/api/v1/a", "/api/v1/b", "/api/v1/c", "/api/v1/d"]);
    const refreshCall = fetchMock.mock.calls.find(([u]) => String(u) === "/api/v1/auth/refresh");
    expect(new Headers(refreshCall?.[1]?.headers).get("X-CSRF-Token")).toBe("tok+1");
  });

  it("a failed refresh surfaces the original 401 and retries only once", async () => {
    const fetchMock = vi.fn<typeof fetch>((input) =>
      String(input) === "/api/v1/auth/refresh"
        ? json({ detail: "no" }, 401)
        : json({ detail: "expired" }, 401),
    );
    vi.stubGlobal("fetch", fetchMock);
    await expect(apiFetch("/api/v1/x")).rejects.toMatchObject({
      status: 401,
      message: "expired",
    });
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("an anonymous visitor (no csrf cookie) never attempts a refresh", async () => {
    setCsrf(null);
    const fetchMock = vi.fn(() => json({ detail: "Missing authentication token" }, 401));
    vi.stubGlobal("fetch", fetchMock);
    expect(await fetchSession()).toEqual({ kind: "anonymous" });
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(readCsrfCookie()).toBe("");
  });

  it("tells the owner, a refused account and other failures apart", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() => json({ sub: "usr_owner", email: "owner@example.com" })),
    );
    expect(await fetchSession()).toEqual({
      kind: "owner",
      owner: { sub: "usr_owner", email: "owner@example.com" },
    });
    vi.stubGlobal(
      "fetch",
      vi.fn(() => json({ detail: "private" }, 403)),
    );
    expect(await fetchSession()).toEqual({ kind: "refused" });
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.resolve(new Response("oops", { status: 500 }))),
    );
    await expect(fetchSession()).rejects.toEqual(new ApiError(500, "Request failed (500)"));
  });

  it("sends X-CSRF-Token on unsafe methods only and handles 204", async () => {
    const fetchMock = vi.fn<typeof fetch>((input) =>
      String(input).endsWith("/logout")
        ? Promise.resolve(new Response(null, { status: 204 }))
        : json({}),
    );
    vi.stubGlobal("fetch", fetchMock);
    await expect(logout()).resolves.toBeUndefined();
    await apiFetch("/api/v1/location");
    const [logoutInit, getInit] = fetchMock.mock.calls.map(
      ([, init]) => new Headers(init?.headers),
    );
    expect(logoutInit.get("X-CSRF-Token")).toBe("tok+1");
    expect(getInit.get("X-CSRF-Token")).toBeNull();
    expect(fetchMock.mock.calls[0][1]).toMatchObject({
      method: "POST",
      credentials: "same-origin",
    });
  });

  it("builds a resume URL that returns to the current page", () => {
    expect(resumeUrl("/owner?x=1")).toBe("/api/v1/auth/resume?return_to=%2Fowner%3Fx%3D1");
    window.history.replaceState(null, "", "/history?unit=c");
    expect(resumeUrl()).toBe("/api/v1/auth/resume?return_to=%2Fhistory%3Funit%3Dc");
    window.history.replaceState(null, "", "/");
    expect(resumeUrl()).toBe("/api/v1/auth/resume?return_to=%2F");
  });

  it.each([
    "/",
    "/history",
    "/history?unit=c&range=7d",
    "/a/b/c?q=%20x",
    "/data/now.json",
    "/x?next=/y#frag",
    "/ünïcode/ok",
  ])("return_to for %s decodes to the same same-origin path", (path) => {
    const url = new URL(resumeUrl(path), "https://weather.example.test");
    expect(url.pathname).toBe("/api/v1/auth/resume");
    expect(url.searchParams.get("return_to")).toBe(path);
  });

  it("reports a session lost only after refresh fails, and never for auth routes", async () => {
    const lost = vi.fn();
    const stop = onSessionLost(lost);
    vi.stubGlobal(
      "fetch",
      vi.fn(() => json({ detail: "expired" }, 401)),
    );
    await expect(apiFetch("/data/now.json")).rejects.toMatchObject({ status: 401 });
    expect(lost).toHaveBeenCalledTimes(1);
    await expect(apiFetch("/api/v1/auth/resume")).rejects.toMatchObject({ status: 401 });
    expect(lost).toHaveBeenCalledTimes(1);
    stop();
    await expect(apiFetch("/api/v1/x")).rejects.toMatchObject({ status: 401 });
    expect(lost).toHaveBeenCalledTimes(1);
  });
});
