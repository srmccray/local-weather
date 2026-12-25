import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "../App";
import { navigation } from "../api/session";
import { SessionGate } from "../SessionGate";
import { OWNER_KEY } from "./snapshot";

const owner = { sub: "usr_owner", email: "owner@example.com" };
const now = {
  schema: 1,
  generated_at: "2026-12-25T15:40:00Z",
  location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
  sources: [],
  primary: null,
  station_names: {},
  stations: {},
  today: {
    high_c: null,
    low_c: null,
    precip_mm: null,
    pressure_tendency_hpa: null,
    pressure_trend: null,
  },
};

let assign: ReturnType<typeof vi.spyOn>;
let deleted: string[];
beforeEach(() => {
  assign = vi.spyOn(navigation, "assign").mockImplementation(() => undefined);
  deleted = [];
  vi.stubGlobal("caches", {
    keys: async () => ["lw-shell-abc", "other-app"],
    delete: async (name: string) => {
      deleted.push(name);
      return true;
    },
  });
});
afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  localStorage.clear();
});

const gated = () =>
  render(
    <SessionGate>
      <App />
    </SessionGate>,
  );

describe("TASK-0020 offline and cold wake", () => {
  it("shows skeletons with no weather while the session check is pending", async () => {
    let answer: (r: Response) => void = () => undefined;
    vi.stubGlobal(
      "fetch",
      vi.fn<typeof fetch>((input) =>
        String(input) === "/api/v1/auth/me"
          ? new Promise<Response>((resolve) => (answer = resolve))
          : Promise.resolve(new Response("", { status: 404 })),
      ),
    );
    gated();
    const main = screen.getByRole("main");
    expect(main).toHaveAttribute("aria-busy", "true");
    expect(screen.getByLabelText("Loading current conditions")).toBeInTheDocument();
    expect(screen.queryByText("Greenbank, WA")).toBeNull();
    expect(screen.queryByRole("heading", { name: "Signing you in…" })).toBeNull();
    await act(async () => answer(new Response(JSON.stringify(owner))));
    expect(await screen.findByText("owner@example.com")).toBeInTheDocument();
    expect(screen.queryByLabelText("Loading current conditions")).toBeNull();
    expect(JSON.parse(localStorage.getItem(OWNER_KEY) ?? "")).toEqual({ sub: "usr_owner" });
  });

  it("opens the cached dashboard offline for a remembered owner, then rechecks online", async () => {
    localStorage.setItem(OWNER_KEY, JSON.stringify({ sub: "usr_owner" }));
    let offline = true;
    vi.stubGlobal(
      "fetch",
      vi.fn<typeof fetch>(async (input) => {
        const url = String(input);
        if (url === "/api/v1/auth/me") {
          if (offline) throw new TypeError("Failed to fetch");
          return new Response(JSON.stringify(owner));
        }
        if (url.endsWith("/now.json")) return new Response(JSON.stringify(now));
        return new Response("", { status: 404 });
      }),
    );
    gated();
    expect(await screen.findByText(/^Offline · showing data from/)).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Greenbank, WA");
    offline = false;
    await act(async () => window.dispatchEvent(new Event("online")));
    expect(await screen.findByText("owner@example.com")).toBeInTheDocument();
    expect(screen.queryByText(/^Offline ·/)).toBeNull();
  });

  it("without a remembered owner, offline is unavailable and paints no weather", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn<typeof fetch>(async () => {
        throw new TypeError("Failed to fetch");
      }),
    );
    gated();
    expect(await screen.findByRole("heading", { name: "Service unavailable" })).toBeInTheDocument();
    expect(screen.queryByText("Greenbank, WA")).toBeNull();
  });

  it("signing out deletes the lw-* caches and the remembered owner", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn<typeof fetch>(async (input) =>
        String(input) === "/api/v1/auth/me"
          ? new Response(JSON.stringify(owner))
          : new Response(null, { status: 204 }),
      ),
    );
    gated();
    fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));
    await waitFor(() => expect(assign).toHaveBeenCalled());
    expect(deleted).toEqual(["lw-shell-abc"]);
    expect(localStorage.getItem(OWNER_KEY)).toBeNull();
  });

  it("a refused or signed-out session keeps no weather", async () => {
    localStorage.setItem(OWNER_KEY, JSON.stringify({ sub: "usr_owner" }));
    vi.stubGlobal(
      "fetch",
      vi.fn<typeof fetch>(async () => new Response("{}", { status: 401 })),
    );
    gated();
    await waitFor(() => expect(assign).toHaveBeenCalled());
    await waitFor(() => expect(deleted).toEqual(["lw-shell-abc"]));
    expect(localStorage.getItem(OWNER_KEY)).toBeNull();
  });
});
