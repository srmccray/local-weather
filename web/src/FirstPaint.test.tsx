import { act, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { FIRST_PAINT_CAP_MS, useFirstPaint } from "./FirstPaint";

function Probe() {
  return <p>{useFirstPaint() ? "ready" : "waiting"}</p>;
}

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("first paint (TASK-0073)", () => {
  it("waits for the banner, hero and 48-hour models to settle, even when one fails", async () => {
    const pending: Record<string, (r: Response) => void> = {};
    vi.stubGlobal(
      "fetch",
      vi.fn<typeof fetch>((input) => new Promise((resolve) => (pending[String(input)] = resolve))),
    );
    render(<Probe />);
    expect(screen.getByText("waiting")).toBeInTheDocument();
    expect(Object.keys(pending).sort()).toEqual([
      "/data/alerts.json",
      "/data/hourly.json",
      "/data/now.json",
    ]);
    await act(async () => pending["/data/now.json"](new Response("{}")));
    await act(async () => pending["/data/alerts.json"](new Response("", { status: 404 })));
    expect(screen.getByText("waiting")).toBeInTheDocument();
    await act(async () => pending["/data/hourly.json"](new Response("{}")));
    expect(await screen.findByText("ready")).toBeInTheDocument();
  });

  it("never waits longer than the cap", async () => {
    vi.useFakeTimers();
    vi.stubGlobal(
      "fetch",
      vi.fn<typeof fetch>(() => new Promise(() => undefined)),
    );
    render(<Probe />);
    expect(screen.getByText("waiting")).toBeInTheDocument();
    await act(async () => vi.advanceTimersByTime(FIRST_PAINT_CAP_MS - 1));
    expect(screen.getByText("waiting")).toBeInTheDocument();
    await act(async () => vi.advanceTimersByTime(1));
    expect(screen.getByText("ready")).toBeInTheDocument();
  });
});
