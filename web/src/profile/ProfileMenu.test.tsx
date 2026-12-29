import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "../App";
import { navigation } from "../api/session";
import { SessionGate } from "../SessionGate";
import { initial } from "./ProfileMenu";

const owner = { sub: "usr_owner", email: "owner@example.com" };

function route(healthy: boolean) {
  return vi.fn<typeof fetch>(async (input) => {
    const url = String(input);
    if (url === "/healthz")
      return healthy
        ? new Response(JSON.stringify({ status: "ok", version: "1.2.3", environment: "test" }))
        : new Response("", { status: 503 });
    if (url === "/api/v1/auth/me") return new Response(JSON.stringify(owner));
    if (url === "/api/v1/auth/logout") return new Response(null, { status: 204 });
    return new Response("", { status: 404 });
  });
}

const gated = () =>
  render(
    <SessionGate>
      <App />
    </SessionGate>,
  );

beforeEach(() => {
  vi.spyOn(navigation, "assign").mockImplementation(() => undefined);
  localStorage.clear();
});
afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

const panel = () => screen.getByRole("dialog", { name: "Profile and settings", hidden: true });

describe("profile menu (TASK-0061)", () => {
  it("the initial is the email's first letter, uppercased", () => {
    expect(initial("owner@example.com")).toBe("O");
    expect(initial("  wren@x")).toBe("W");
    expect(initial("")).toBe("?");
    expect(initial(null)).toBe("?");
  });

  it("the header holds only the title and the profile button", async () => {
    vi.stubGlobal("fetch", route(true));
    gated();
    const button = await screen.findByRole("button", { name: "Profile and settings" });
    const header = button.closest("header")!;
    const outsidePanel = (sel: string) =>
      [...header.querySelectorAll(sel)].filter((el) => !panel().contains(el));
    expect(outsidePanel("button")).toEqual([button]);
    expect(outsidePanel('[role="group"], [role="status"]')).toEqual([]);
    expect(panel()).toHaveAttribute("data-open", "false");
    expect(button).toHaveAttribute("aria-expanded", "false");
  });

  it("opens with the owner, units, theme, status and sign-out, and focuses the first control", async () => {
    vi.stubGlobal("fetch", route(true));
    gated();
    fireEvent.click(await screen.findByRole("button", { name: "Profile and settings" }));
    expect(panel()).toHaveAttribute("data-open", "true");
    expect(panel()).toHaveTextContent("owner@example.com");
    expect(await screen.findByText("Service online · v1.2.3")).toBeInTheDocument();
    expect(screen.getByRole("group", { name: "Units" })).toBeInTheDocument();
    expect(screen.getByRole("group", { name: "Theme" })).toBeInTheDocument();
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "US" }));
  });

  it("reads in groups: who is signed in, Display, places, then Sign out (TASK-0112)", async () => {
    vi.stubGlobal("fetch", route(true));
    gated();
    fireEvent.click(await screen.findByRole("button", { name: "Profile and settings" }));
    expect(await screen.findByText("Service online · v1.2.3")).toBeInTheDocument();
    const identity = panel().querySelector(".profile-identity")!;
    expect(identity).toHaveTextContent(/^OSigned in asowner@example\.comService online/);
    const display = screen.getByRole("region", { name: "Display" });
    for (const name of ["Units", "Theme", "Backdrop"])
      expect(display).toContainElement(screen.getByRole("group", { name }));
    const places = screen.getByRole("navigation", { name: "Go to" });
    expect(places).toContainElement(screen.getByRole("link", { name: /Data explorer/ }));
    const order = [identity, display, places, screen.getByRole("button", { name: "Sign out" })];
    for (let i = 1; i < order.length; i++)
      expect(
        order[i - 1].compareDocumentPosition(order[i]) & Node.DOCUMENT_POSITION_FOLLOWING,
      ).toBeTruthy();
  });

  it("the status line reports an unhealthy service inside the menu", async () => {
    vi.stubGlobal("fetch", route(false));
    gated();
    fireEvent.click(await screen.findByRole("button", { name: /Profile and settings/ }));
    await waitFor(() =>
      expect(panel().querySelector(".profile-identity [role=status]")).toHaveAttribute(
        "data-state",
        "error",
      ),
    );
  });

  it("Escape closes it and returns focus to the button", async () => {
    vi.stubGlobal("fetch", route(true));
    gated();
    const button = await screen.findByRole("button", { name: "Profile and settings" });
    fireEvent.click(button);
    fireEvent.keyDown(document, { key: "Escape" });
    expect(panel()).toHaveAttribute("data-open", "false");
    expect(document.activeElement).toBe(button);
  });

  it("an outside click and focus leaving both close it", async () => {
    vi.stubGlobal("fetch", route(true));
    gated();
    const button = await screen.findByRole("button", { name: "Profile and settings" });
    fireEvent.click(button);
    fireEvent.pointerDown(document.body);
    expect(panel()).toHaveAttribute("data-open", "false");
    fireEvent.click(button);
    const outside = document.createElement("button");
    document.body.append(outside);
    fireEvent.blur(screen.getByRole("button", { name: "Sign out" }), { relatedTarget: outside });
    expect(panel()).toHaveAttribute("data-open", "false");
    outside.remove();
  });

  it("choosing Metric keeps the menu open and converts the page", async () => {
    vi.stubGlobal("fetch", route(true));
    gated();
    fireEvent.click(await screen.findByRole("button", { name: "Profile and settings" }));
    fireEvent.click(screen.getByRole("button", { name: "Metric" }));
    expect(screen.getByRole("button", { name: "Metric" })).toHaveAttribute("aria-pressed", "true");
    expect(panel()).toHaveAttribute("data-open", "true");
    expect(localStorage.getItem("lw.units")).toBe("Metric");
  });

  it("an unhealthy service shows on the button's name", async () => {
    vi.stubGlobal("fetch", route(false));
    gated();
    expect(
      await screen.findByRole("button", { name: "Profile and settings (service unavailable)" }),
    ).toBeInTheDocument();
  });

  it("Sign out closes the menu and goes to sign-in", async () => {
    vi.stubGlobal("fetch", route(true));
    gated();
    fireEvent.click(await screen.findByRole("button", { name: "Profile and settings" }));
    fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
    expect(panel()).toHaveAttribute("data-open", "false");
    await waitFor(() => expect(navigation.assign).toHaveBeenCalled());
  });
});
