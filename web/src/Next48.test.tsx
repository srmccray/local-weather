import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Next48 } from "./Next48";
import { ThemeProvider } from "./ThemeContext";
import { UnitsProvider } from "./UnitsContext";

// 2026-12-25 07:00 PST.
const START = Date.parse("2026-12-25T15:00:00Z");
const envelope = {
  schema: 1,
  generated_at: new Date(START).toISOString(),
  location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
  sources: [],
};

function hourly() {
  return {
    ...envelope,
    station: "K0S9",
    observations: [],
    forecast: null,
    hours: Array.from({ length: 48 }, (_, i) => ({
      valid_at: new Date(START + i * 3_600_000).toISOString(),
      temperature_c: 5 + (i % 6),
      dewpoint_c: 3,
      humidity_pct: 80,
      wind_speed_ms: 5.4,
      wind_gust_ms: i === 1 ? null : 9,
      wind_dir_deg: 180,
      // 70% from 15:00 local (index 8), with 0.12 in in that hour.
      precip_probability_pct: i >= 8 && i < 12 ? 70 : 10,
      precip_mm: i === 8 ? 3 : 0,
      sky_cover_pct: 90,
    })),
  };
}

const sunDay = (date: string, rise: string, set: string) => ({
  date,
  sun: {
    civil_dawn: null,
    sunrise: rise,
    solar_noon: rise,
    sunset: set,
    civil_dusk: null,
    golden_morning: null,
    golden_evening: null,
    day_length_s: null,
    day_length_change_s: null,
  },
  moon: { name: "Full Moon", illumination: 1, age_days: 15 },
});

const almanac = {
  ...envelope,
  // Sunset 16:20 and sunrise 07:57 local.
  days: [
    sunDay("2026-12-25", "2026-12-25T15:57:00Z", "2026-12-26T00:20:00Z"),
    sunDay("2026-12-26", "2026-12-26T15:57:00Z", "2026-12-27T00:20:00Z"),
    sunDay("2026-12-27", "2026-12-27T15:57:00Z", "2026-12-28T00:20:00Z"),
  ],
  next_phases: { new: "", first_quarter: "", full: "", last_quarter: "" },
};

async function show() {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date(START + 60_000));
  vi.stubGlobal(
    "fetch",
    vi.fn<typeof fetch>(async (input) => {
      const body = String(input).endsWith("almanac.json") ? almanac : hourly();
      return new Response(JSON.stringify(body), {
        headers: { "Content-Type": "application/json" },
      });
    }),
  );
  const view = render(
    <UnitsProvider>
      <ThemeProvider>
        <Next48 />
      </ThemeProvider>
    </UnitsProvider>,
  );
  await act(async () => {});
  return view;
}

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  localStorage.clear();
});

describe("US-0018 next-48-hours chart", () => {
  it("summarizes the next rain and labels the 3 PM bar", async () => {
    const { container } = await show();
    expect(await screen.findByText("Rain likely after 3 PM")).toBeInTheDocument();
    const bar = container.querySelector('rect[data-hour="2026-12-25T23:00:00.000Z"]');
    expect(bar?.querySelector("title")?.textContent).toBe("3 PM: 70%");
    // QPF is labelled where an hour has at least 0.01 in.
    expect([...container.querySelectorAll(".chart-qpf")].map((t) => t.textContent)).toEqual([
      "0.12",
    ]);
    expect(container.querySelectorAll(".chart-arrow")).toHaveLength(16);
  });

  it("is keyboard scrubbable and announces the hour", async () => {
    const { container } = await show();
    const chart = await screen.findByRole("slider", { name: "Hour of the next 48 hours" });
    chart.focus();
    expect(chart).toHaveAttribute("aria-valuenow", "0");
    fireEvent.keyDown(chart, { key: "ArrowRight" });
    expect(chart).toHaveAttribute("aria-valuenow", "1");
    const readout = container.querySelector(".next48-readout");
    expect(readout).toHaveAttribute("aria-live", "polite");
    expect(readout).toHaveTextContent("8 AM: 43 °F, rain 10%, wind S 12 mph");
    fireEvent.keyDown(chart, { key: "End" });
    expect(chart).toHaveAttribute("aria-valuenow", "47");
    fireEvent.keyDown(chart, { key: "ArrowRight" });
    expect(chart).toHaveAttribute("aria-valuenow", "47");
    fireEvent.keyDown(chart, { key: "Home" });
    fireEvent.keyDown(chart, { key: "ArrowLeft" });
    expect(chart).toHaveAttribute("aria-valuenow", "0");
    expect(chart).toHaveAttribute(
      "aria-valuetext",
      "7 AM: 41 °F, rain 10%, wind S 12 gusting 20 mph",
    );
  });

  it("shades night from the real sun times", async () => {
    const { container } = await show();
    await screen.findByText("Rain likely after 3 PM");
    const nights = [...container.querySelectorAll(".chart-night")].map((r) => [
      r.getAttribute("data-start"),
      r.getAttribute("data-end"),
    ]);
    expect(nights).toEqual([
      ["2026-12-25T15:00:00.000Z", "2026-12-25T15:57:00.000Z"],
      ["2026-12-26T00:20:00.000Z", "2026-12-26T15:57:00.000Z"],
      ["2026-12-27T00:20:00.000Z", "2026-12-27T14:00:00.000Z"],
    ]);
  });
});
