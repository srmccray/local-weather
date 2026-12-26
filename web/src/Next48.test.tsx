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

const shift = (iso: string, min: number) => new Date(Date.parse(iso) + min * 60_000).toISOString();
// Civil twilight runs 35 minutes either side of the sun, as in a Greenbank December.
const sunDay = (date: string, rise: string, set: string) => ({
  date,
  sun: {
    civil_dawn: shift(rise, -35),
    sunrise: rise,
    solar_noon: rise,
    sunset: set,
    civil_dusk: shift(set, 35),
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
  it("summarizes the next rain and draws the meteogram rows", async () => {
    const { container } = await show();
    expect(await screen.findByText("Rain likely after 3 PM")).toBeInTheDocument();
    // Only the wet hour gets a bar, coloured by intensity: 3 mm/h is heavy (level 3).
    const bars = [...container.querySelectorAll(".chart-rain")];
    expect(bars.map((b) => [b.getAttribute("data-hour"), b.getAttribute("data-level")])).toEqual([
      ["2026-12-25T23:00:00.000Z", "3"],
    ]);
    expect(container.querySelector(".chart-pop")?.getAttribute("d")).toMatch(/^M/);
    expect(container.querySelector(".chart-feels")?.getAttribute("d")).toMatch(/^M/);
    expect(container.querySelector(".chart-temp-area")?.getAttribute("d")).toMatch(/Z$/);
    // An arrow every 3 h; the hour without a gust has no gust tick.
    expect(container.querySelectorAll(".chart-arrow")).toHaveLength(16);
    expect(container.querySelectorAll(".chart-gust-tick")).toHaveLength(16);
    // A condition icon every 3 h.
    const icons = container.querySelectorAll(".meteogram-icons > span");
    expect(icons).toHaveLength(16);
    expect(container.querySelector(".chart-now")?.getAttribute("data-at")).toBe(
      new Date(START + 60_000).toISOString(),
    );
  });

  it("is keyboard scrubbable by hour, six hours and the ends", async () => {
    const { container } = await show();
    const chart = await screen.findByRole("slider", { name: "Hour of the next 48 hours" });
    chart.focus();
    expect(chart).toHaveAttribute("aria-valuenow", "0");
    fireEvent.keyDown(chart, { key: "ArrowRight" });
    expect(chart).toHaveAttribute("aria-valuenow", "1");
    expect(container.querySelector(".next48-readout")).toHaveTextContent(
      "8 AM: 43 °F (feels 36°), rain 10%, wind S 12 mph",
    );
    fireEvent.keyDown(chart, { key: "PageDown" });
    expect(chart).toHaveAttribute("aria-valuenow", "7");
    fireEvent.keyDown(chart, { key: "PageUp" });
    fireEvent.keyDown(chart, { key: "PageUp" });
    expect(chart).toHaveAttribute("aria-valuenow", "0");
    fireEvent.keyDown(chart, { key: "End" });
    expect(chart).toHaveAttribute("aria-valuenow", "47");
    fireEvent.keyDown(chart, { key: "ArrowRight" });
    expect(chart).toHaveAttribute("aria-valuenow", "47");
    fireEvent.keyDown(chart, { key: "Home" });
    fireEvent.keyDown(chart, { key: "ArrowLeft" });
    expect(chart).toHaveAttribute("aria-valuenow", "0");
    expect(chart).toHaveAttribute(
      "aria-valuetext",
      "7 AM: 41 °F (feels 34°), rain 10%, wind S 12 gusting 20 mph",
    );
    // Keyboard moves are announced by the slider itself, not the live region.
    expect(screen.getByTestId("next48-announce")).toHaveTextContent("");
    expect(screen.getByTestId("next48-announce")).toHaveAttribute("aria-live", "polite");
  });

  it("shades night from civil dusk to civil dawn", async () => {
    const { container } = await show();
    await screen.findByText("Rain likely after 3 PM");
    const nights = [...container.querySelectorAll(".chart-night")].map((r) => [
      r.getAttribute("data-start"),
      r.getAttribute("data-end"),
    ]);
    expect(nights).toEqual([
      ["2026-12-25T15:00:00.000Z", "2026-12-25T15:22:00.000Z"],
      ["2026-12-26T00:55:00.000Z", "2026-12-26T15:22:00.000Z"],
      ["2026-12-27T00:55:00.000Z", "2026-12-27T14:00:00.000Z"],
    ]);
  });

  it("offers the numbers as a table", async () => {
    await show();
    const summary = await screen.findByText("Show as table");
    fireEvent.click(summary);
    const rows = screen.getAllByRole("row");
    expect(rows).toHaveLength(49);
    expect(rows[1]).toHaveTextContent("7 AM");
  });
});
