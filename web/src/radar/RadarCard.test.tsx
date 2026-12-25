import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { RadarCard } from "./RadarCard";
import recorded from "./weather-maps.fixture.json";

const past = recorded.radar.past;
const NEWEST = past[past.length - 1];
// Ten minutes after the newest recorded frame.
const NOW = (NEWEST.time + 600) * 1000;

function stubMotion(reduce: boolean) {
  vi.stubGlobal(
    "matchMedia",
    vi.fn((query: string) => ({
      matches: reduce && query.includes("reduce"),
      media: query,
      addEventListener: () => {},
      removeEventListener: () => {},
    })),
  );
}

async function show({ reduce = false, ok = true } = {}) {
  vi.useFakeTimers();
  vi.setSystemTime(new Date(NOW));
  stubMotion(reduce);
  const fetchMock = vi.fn<typeof fetch>(async () =>
    ok
      ? new Response(JSON.stringify(recorded), { headers: { "Content-Type": "application/json" } })
      : new Response("", { status: 503 }),
  );
  vi.stubGlobal("fetch", fetchMock);
  const view = render(<RadarCard />);
  await act(async () => {});
  return { ...view, fetchMock };
}

const image = (c: HTMLElement) => c.querySelector<HTMLImageElement>("img.radar-image");

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("US-0023 radar card", () => {
  it("plays the frames oldest to newest with their times", async () => {
    const { container, fetchMock } = await show();
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("https://api.rainviewer.com/public/weather-maps.json");
    expect(init).toMatchObject({ credentials: "omit", referrerPolicy: "no-referrer" });
    expect(image(container)?.dataset.time).toBe(String(NEWEST.time));
    expect(screen.getByRole("button", { name: "Pause" })).toHaveAttribute("aria-pressed", "true");
    // The newest frame holds 1.5 s, then the loop restarts at the oldest.
    await act(async () => vi.advanceTimersByTime(1500));
    expect(image(container)?.dataset.time).toBe(String(past[0].time));
    expect(screen.getByRole("slider", { name: "Radar frame" })).toHaveValue("0");
    expect(container.querySelector(".radar-time")).toHaveTextContent(
      /^\d{1,2}:\d{2} [AP]M, 2 h 10 min ago$/,
    );
    await act(async () => vi.advanceTimersByTime(500));
    expect(image(container)?.dataset.time).toBe(String(past[1].time));
    expect(container.querySelector(".radar-time")).toHaveTextContent(/, 2 h ago$/);
    expect(image(container)?.getAttribute("src")).toBe(
      `https://tilecache.rainviewer.com${past[1].path}/512/7/20/44/2/1_1.png`,
    );
    expect(image(container)).toHaveAttribute("referrerpolicy", "no-referrer");
    fireEvent.click(screen.getByRole("button", { name: "Pause" }));
    await act(async () => vi.advanceTimersByTime(5000));
    expect(image(container)?.dataset.time).toBe(String(past[1].time));
  });

  it("shows the latest frame paused under reduced motion", async () => {
    const { container } = await show({ reduce: true });
    expect(screen.getByRole("button", { name: "Play" })).toHaveAttribute("aria-pressed", "false");
    await act(async () => vi.advanceTimersByTime(10_000));
    expect(image(container)?.dataset.time).toBe(String(NEWEST.time));
    expect(container.querySelector(".radar-time")).toHaveTextContent("10 min ago");
  });

  it("steps with the slider, which pauses the loop", async () => {
    const { container } = await show();
    fireEvent.change(screen.getByRole("slider", { name: "Radar frame" }), {
      target: { value: "4" },
    });
    expect(image(container)?.dataset.time).toBe(String(past[4].time));
    expect(screen.getByRole("button", { name: "Play" })).toBeInTheDocument();
  });

  it("says radar is unavailable but still draws the coastline", async () => {
    const { container } = await show({ ok: false });
    expect(screen.getByText("Radar unavailable")).toBeInTheDocument();
    expect(image(container)).toBeNull();
    expect(container.querySelector(".radar-coast")?.getAttribute("d")?.length).toBeGreaterThan(
      1000,
    );
    expect(screen.getByRole("img", { name: /radar unavailable/ })).toBeTruthy();
  });

  it("credits RainViewer", async () => {
    await show();
    const link = screen.getByRole("link", { name: "Weather data by RainViewer" });
    expect(link).toHaveAttribute("href", "https://www.rainviewer.com/");
    expect(link).toHaveAttribute("rel", "noreferrer");
  });
});
