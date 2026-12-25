import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";

afterEach(() => {
  document.cookie = "csrf_token=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/";
  vi.unstubAllGlobals();
});

const health = { status: "ok", version: "1.2.3", environment: "test" };

function route(me: () => Response) {
  return vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url === "/healthz") return new Response(JSON.stringify(health));
    if (url === "/api/v1/auth/me") return me();
    if (url === "/api/v1/auth/logout") return new Response(null, { status: 204 });
    return new Response("", { status: 404 });
  });
}

describe("App shell", () => {
  it("shows the public location, a healthy service chip and an owner sign-in link", async () => {
    vi.stubGlobal(
      "fetch",
      route(() => new Response(JSON.stringify({ detail: "Missing" }), { status: 401 })),
    );
    render(<App />);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Greenbank, WA");
    expect(await screen.findByText("Service online · v1.2.3")).toBeInTheDocument();
    const link = await screen.findByRole("link", { name: "Owner sign in" });
    expect(link).toHaveAttribute("href", "/api/v1/auth/login?return_to=%2F");
  });

  it("reports an unavailable service", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response("", { status: 503 })),
    );
    render(<App />);
    expect(await screen.findByText("Service unavailable")).toBeInTheDocument();
  });

  it("shows the signed-in owner and signs out", async () => {
    document.cookie = "csrf_token=abc; path=/";
    const fetchMock = route(() => new Response(JSON.stringify({ sub: "usr_owner", email: "owner@example.com" })));
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);
    expect(await screen.findByText("owner@example.com")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
    expect(await screen.findByRole("link", { name: "Owner sign in" })).toBeInTheDocument();
    expect(fetchMock.mock.calls.some(([u]) => String(u) === "/api/v1/auth/logout")).toBe(true);
  });
});
