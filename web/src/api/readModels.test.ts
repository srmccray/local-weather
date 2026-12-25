import { afterEach, describe, expect, it, vi } from "vitest";
import { fetchReadModel } from "./readModels";
import { onSessionLost } from "./session";

const NOW_DOC = {
  schema: 1,
  generated_at: "2026-12-25T05:00:00+00:00",
  location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
  sources: [],
  primary: "K0S9",
  stations: {},
};

afterEach(() => {
  document.cookie =
    "csrf_token=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/";
  vi.unstubAllGlobals();
});

describe("read models (TASK-0031)", () => {
  it("loads now.json from /data without touching the API", async () => {
    const fetchMock = vi.fn<typeof fetch>(() =>
      Promise.resolve(new Response(JSON.stringify(NOW_DOC), { status: 200 })),
    );
    vi.stubGlobal("fetch", fetchMock);
    const doc = await fetchReadModel("now.json");
    expect(doc.primary).toBe("K0S9");
    expect(doc.location).toEqual({
      label: "Greenbank, WA",
      latitude: 48.09,
      longitude: -122.58,
    });
    const urls = fetchMock.mock.calls.map(([input]) => String(input));
    expect(urls).toEqual(["/data/now.json"]);
    expect(urls.some((url) => url.startsWith("/api/v1/"))).toBe(false);
  });

  it("a 401 from /data/* triggers the session-lost redirect", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn<typeof fetch>(() =>
        Promise.resolve(new Response(null, { status: 401 })),
      ),
    );
    const lost = vi.fn();
    const stop = onSessionLost(lost);
    await expect(fetchReadModel("hourly.json")).rejects.toMatchObject({
      status: 401,
    });
    expect(lost).toHaveBeenCalledOnce();
    stop();
  });

  it("refreshes once on a 401 (re-minting the site cookie) and retries the read model", async () => {
    document.cookie = "csrf_token=tok; path=/";
    let dataCalls = 0;
    const fetchMock = vi.fn<typeof fetch>((input) => {
      if (String(input) === "/api/v1/auth/refresh")
        return Promise.resolve(new Response(null, { status: 204 }));
      dataCalls += 1;
      return Promise.resolve(
        dataCalls === 1
          ? new Response(null, { status: 401 })
          : new Response(JSON.stringify(NOW_DOC)),
      );
    });
    vi.stubGlobal("fetch", fetchMock);
    const lost = vi.fn();
    const stop = onSessionLost(lost);
    await expect(fetchReadModel("now.json")).resolves.toMatchObject({
      schema: 1,
    });
    expect(fetchMock.mock.calls.map(([input]) => String(input))).toEqual([
      "/data/now.json",
      "/api/v1/auth/refresh",
      "/data/now.json",
    ]);
    expect(lost).not.toHaveBeenCalled();
    stop();
  });
});
