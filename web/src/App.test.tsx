import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";

afterEach(() => vi.unstubAllGlobals());

describe("App shell", () => {
  it("shows the public location and a healthy service chip", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify({ status: "ok", version: "1.2.3", environment: "test" }))),
    );
    render(<App />);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Greenbank, WA");
    expect(await screen.findByText("Service online · v1.2.3")).toBeInTheDocument();
  });

  it("reports an unavailable service", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response("", { status: 503 })));
    render(<App />);
    expect(await screen.findByText("Service unavailable")).toBeInTheDocument();
  });
});
