import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { SkyCard } from "./SkyCard";
import { ThemeProvider, ThemeToggle } from "./ThemeContext";

const almanac = {
  schema: 1,
  generated_at: "2026-12-25T17:00:00Z",
  location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
  sources: [],
  days: [
    {
      date: "2026-12-25",
      sun: {
        civil_dawn: "2026-12-25T15:21:00Z",
        sunrise: "2026-12-25T15:59:00Z",
        solar_noon: "2026-12-25T20:10:00Z",
        sunset: "2026-12-26T00:21:00Z",
        civil_dusk: "2026-12-26T00:57:00Z",
        golden_morning: { start: "2026-12-25T15:36:00Z", end: "2026-12-25T16:52:00Z" },
        golden_evening: { start: "2026-12-25T23:27:00Z", end: "2026-12-26T00:43:00Z" },
        day_length_s: 30120,
        day_length_change_s: 21,
      },
      moon: { name: "Waxing Gibbous", illumination: 0.92, age_days: 12.1 },
    },
  ],
  next_phases: {
    new: "2027-01-07T20:24:00Z",
    first_quarter: "2027-01-15T20:34:00Z",
    full: "2026-12-24T01:28:00Z",
    last_quarter: "2026-12-31T15:00:00Z",
  },
};

async function show(nowIso: string) {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date(nowIso));
  vi.stubGlobal(
    "fetch",
    vi.fn<typeof fetch>(
      async () =>
        new Response(JSON.stringify(almanac), { headers: { "Content-Type": "application/json" } }),
    ),
  );
  render(
    <ThemeProvider>
      <ThemeToggle />
      <SkyCard />
    </ThemeProvider>,
  );
  await act(async () => {});
}

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  localStorage.clear();
  delete document.documentElement.dataset.theme;
});

describe("US-0022 sky card and theme", () => {
  it("shows sunrise, sunset, daylight change, golden hours and the moon", async () => {
    await show("2026-12-25T17:00:00Z");
    expect(await screen.findByText("7:59 AM")).toBeInTheDocument();
    expect(screen.getByText("4:21 PM")).toBeInTheDocument();
    expect(screen.getByText(/8h 22m/)).toBeInTheDocument();
    expect(screen.getByLabelText("+21s from yesterday")).toBeInTheDocument();
    expect(screen.getByText("7:36 AM–8:52 AM, 3:27 PM–4:43 PM")).toBeInTheDocument();
    expect(screen.getByText("Waxing Gibbous")).toBeInTheDocument();
    expect(screen.getByText(/92% lit/)).toBeInTheDocument();
    const phases = screen.getByRole("list", { name: "Next moon phases" });
    expect(phases.firstChild).toHaveTextContent("Full");
  });

  it("applies the night theme 10 minutes after civil dusk under System", async () => {
    await show("2026-12-26T01:07:00Z");
    expect(document.documentElement.dataset.theme).toBe("night");
  });

  it("uses the day theme in daylight, and an explicit choice wins", async () => {
    await show("2026-12-25T17:00:00Z");
    expect(document.documentElement.dataset.theme).toBe("day");
    fireEvent.click(screen.getByRole("button", { name: "Night" }));
    expect(document.documentElement.dataset.theme).toBe("night");
    expect(localStorage.getItem("lw.theme")).toBe("Night");
  });
});
