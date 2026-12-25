import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";
import { navigation } from "./api/session";
import { SessionGate } from "./SessionGate";

const health = { status: "ok", version: "1.2.3", environment: "test" };
const owner = { sub: "usr_owner", email: "owner@example.com" };

let assign: ReturnType<typeof vi.spyOn>;
beforeEach(() => {
  assign = vi.spyOn(navigation, "assign").mockImplementation(() => undefined);
  window.history.replaceState(null, "", "/history");
});
afterEach(() => {
  document.cookie = "csrf_token=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/";
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

const problem = (status: number) =>
  new Response(JSON.stringify({ detail: "no" }), { status, headers: { "Content-Type": "application/json" } });

function route(me: () => Response, extra: Record<string, () => Response> = {}) {
  return vi.fn<typeof fetch>(async (input) => {
    const url = String(input);
    if (url === "/healthz") return new Response(JSON.stringify(health));
    if (url === "/api/v1/auth/me") return me();
    if (url === "/api/v1/auth/logout") return new Response(null, { status: 204 });
    if (extra[url]) return extra[url]();
    return new Response("", { status: 404 });
  });
}

const gated = () =>
  render(
    <SessionGate>
      <App />
    </SessionGate>,
  );

describe("App behind the session gate (TASK-0040)", () => {
  it("an anonymous visit goes to resume for the same page and paints no weather", async () => {
    vi.stubGlobal("fetch", route(() => problem(401)));
    gated();
    expect(await screen.findByRole("heading", { name: "Signing you in…" })).toBeInTheDocument();
    expect(assign).toHaveBeenCalledWith("/api/v1/auth/resume?return_to=%2Fhistory");
    expect(screen.queryByRole("heading", { name: "Now" })).toBeNull();
    expect(screen.queryByText("Greenbank, WA")).toBeNull();
  });

  it("shows the owner's dashboard, the service chip and sign-out", async () => {
    document.cookie = "csrf_token=abc; path=/";
    const fetchMock = route(() => new Response(JSON.stringify(owner)));
    vi.stubGlobal("fetch", fetchMock);
    gated();
    expect(await screen.findByText("owner@example.com")).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Greenbank, WA");
    expect(await screen.findByText("Service online · v1.2.3")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
    await waitFor(() => expect(assign).toHaveBeenCalledWith("/api/v1/auth/resume?return_to=%2F"));
    const logoutCall = fetchMock.mock.calls.find(([u]) => String(u) === "/api/v1/auth/logout");
    expect(new Headers(logoutCall?.[1]?.headers).get("X-CSRF-Token")).toBe("abc");
  });

  it("an expired session returns to sign-in for the same page", async () => {
    document.cookie = "csrf_token=abc; path=/";
    let expired = false;
    const fetchMock = route(() => (expired ? problem(401) : new Response(JSON.stringify(owner))), {
      "/api/v1/auth/refresh": () => problem(401),
    });
    vi.stubGlobal("fetch", fetchMock);
    gated();
    expect(await screen.findByText("owner@example.com")).toBeInTheDocument();
    expired = true;
    const { apiFetch } = await import("./api/session");
    await act(async () => {
      await expect(apiFetch("/api/v1/auth/me")).rejects.toMatchObject({ status: 401 });
    });
    await waitFor(() => expect(assign).toHaveBeenCalledWith("/api/v1/auth/resume?return_to=%2Fhistory"));
    expect(await screen.findByRole("heading", { name: "Signing you in…" })).toBeInTheDocument();
    expect(screen.queryByText("owner@example.com")).toBeNull();
  });

  it("a non-owner sees only the private notice and can sign out", async () => {
    vi.stubGlobal("fetch", route(() => problem(403)));
    gated();
    expect(await screen.findByRole("heading", { name: "This site is private" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Now" })).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
    await waitFor(() => expect(assign).toHaveBeenCalledWith("/api/v1/auth/resume?return_to=%2F"));
  });

  it("an unreachable service offers a retry", async () => {
    let fail = true;
    vi.stubGlobal(
      "fetch",
      route(() => (fail ? new Response("", { status: 503 }) : new Response(JSON.stringify(owner)))),
    );
    gated();
    expect(await screen.findByRole("heading", { name: "Service unavailable" })).toBeInTheDocument();
    fail = false;
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(await screen.findByText("owner@example.com")).toBeInTheDocument();
    expect(assign).not.toHaveBeenCalled();
  });
});
