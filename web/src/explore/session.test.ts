import { afterEach, describe, expect, it, vi } from "vitest";
import { navigation } from "../api/session";
import { downloadExport, fetchStations } from "./api";

afterEach(() => {
  document.cookie = "csrf_token=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/";
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("the explorer keeps the owner session alive", () => {
  it("refreshes once on a 401 and retries the query", async () => {
    document.cookie = "csrf_token=tok; path=/";
    let calls = 0;
    const fetchMock = vi.fn<typeof fetch>((input) => {
      if (String(input) === "/api/v1/auth/refresh")
        return Promise.resolve(new Response(null, { status: 204 }));
      calls += 1;
      return Promise.resolve(
        calls === 1 ? new Response(null, { status: 401 }) : new Response("[]"),
      );
    });
    vi.stubGlobal("fetch", fetchMock);
    await expect(fetchStations()).resolves.toEqual([]);
    expect(fetchMock.mock.calls.map(([i]) => String(i))).toEqual([
      "/api/v1/stations",
      "/api/v1/auth/refresh",
      "/api/v1/stations",
    ]);
  });

  it("checks the session before the export download", async () => {
    document.cookie = "csrf_token=tok; path=/";
    const order: string[] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn<typeof fetch>((input) => {
        order.push(String(input));
        return Promise.resolve(new Response(JSON.stringify({ sub: "o", email: null })));
      }),
    );
    vi.spyOn(navigation, "assign").mockImplementation((url) => {
      order.push(`assign ${url}`);
    });
    await downloadExport("/api/v1/export.csv?variable=temperature_c");
    expect(order).toEqual(["/api/v1/auth/me", "assign /api/v1/export.csv?variable=temperature_c"]);
  });

  it("still downloads (and fails visibly) when the session check fails", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn<typeof fetch>(() => Promise.reject(new Error("offline"))),
    );
    const assign = vi.spyOn(navigation, "assign").mockImplementation(() => {});
    await downloadExport("/api/v1/export.csv");
    expect(assign).toHaveBeenCalledWith("/api/v1/export.csv");
  });
});
