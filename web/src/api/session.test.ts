import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, apiFetch, fetchOwner, loginUrl, logout, readCsrfCookie } from "./session";

const json = (body: unknown, status = 200) =>
  Promise.resolve(
    new Response(JSON.stringify(body), {
      status,
      headers: { "Content-Type": "application/json" },
    }),
  );

function setCsrf(value: string | null) {
  document.cookie =
    value === null ? "csrf_token=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/" : `csrf_token=${value}; path=/`;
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
      String(input) === "/api/v1/auth/refresh" ? json({ detail: "no" }, 401) : json({ detail: "expired" }, 401),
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
    expect(await fetchOwner()).toBeNull();
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(readCsrfCookie()).toBe("");
  });

  it("returns the owner, maps a refused account to null and rethrows other failures", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() => json({ sub: "usr_owner", email: "owner@example.com" })),
    );
    expect(await fetchOwner()).toEqual({
      sub: "usr_owner",
      email: "owner@example.com",
    });
    vi.stubGlobal(
      "fetch",
      vi.fn(() => json({ detail: "private" }, 403)),
    );
    expect(await fetchOwner()).toBeNull();
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.resolve(new Response("oops", { status: 500 }))),
    );
    await expect(fetchOwner()).rejects.toEqual(new ApiError(500, "Request failed (500)"));
  });

  it("sends X-CSRF-Token on unsafe methods only and handles 204", async () => {
    const fetchMock = vi.fn<typeof fetch>((input) =>
      String(input).endsWith("/logout") ? Promise.resolve(new Response(null, { status: 204 })) : json({}),
    );
    vi.stubGlobal("fetch", fetchMock);
    await expect(logout()).resolves.toBeUndefined();
    await apiFetch("/api/v1/location");
    const [logoutInit, getInit] = fetchMock.mock.calls.map(([, init]) => new Headers(init?.headers));
    expect(logoutInit.get("X-CSRF-Token")).toBe("tok+1");
    expect(getInit.get("X-CSRF-Token")).toBeNull();
    expect(fetchMock.mock.calls[0][1]).toMatchObject({
      method: "POST",
      credentials: "same-origin",
    });
  });

  it("builds a login URL that returns to the current page", () => {
    expect(loginUrl("/owner?x=1")).toBe("/api/v1/auth/login?return_to=%2Fowner%3Fx%3D1");
    expect(loginUrl()).toBe("/api/v1/auth/login?return_to=%2F");
  });
});
